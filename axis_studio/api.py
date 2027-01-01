"""Loopback-only API for the local Studio workspace."""

import os
from pathlib import Path
import secrets
from typing import Annotated, Literal

from fastapi import Depends, FastAPI, Header, HTTPException, Request, Response
from fastapi.responses import JSONResponse
from pydantic import BaseModel, Field

from .providers import CATALOG
from .store import Conflict, NotFound, Store, demo_reference_png


class Title(BaseModel):
    title: str = Field(min_length=1, max_length=160)


class NodeInput(Title):
    kind: Literal["scene", "shot"]
    parent_id: str
    content: str = Field(default="", max_length=12000)
    x: float = Field(default=0, allow_inf_nan=False)
    y: float = Field(default=0, allow_inf_nan=False)


class Position(BaseModel):
    id: str
    x: float = Field(allow_inf_nan=False)
    y: float = Field(allow_inf_nan=False)


class Parent(BaseModel):
    parent_id: str


class ProposalInput(Title):
    node_id: str
    content: str = Field(max_length=12000)
    rationale: str = Field(min_length=1, max_length=4000)
    base_version: int = Field(ge=1)
    evidence_refs: list[str] = Field(default_factory=list, max_length=20)


class Review(BaseModel):
    approve: bool


class Generation(BaseModel):
    node_id: str
    provider: str
    model: str
    duration: int
    prompt: str = Field(min_length=1, max_length=4000)
    source_asset_id: str


class AgentGrant(BaseModel):
    actor: str = Field(min_length=1, max_length=100)


def local_token(directory: Path) -> str:
    configured = os.environ.get("AXIS_STUDIO_TOKEN")
    if configured:
        return configured
    directory.mkdir(parents=True, exist_ok=True)
    path = directory / "founder-token"
    try:
        with path.open("x", encoding="utf-8") as file:
            token = secrets.token_urlsafe(32)
            file.write(token)
        return token
    except FileExistsError:
        token = path.read_text(encoding="utf-8").strip()
        if not token:
            raise RuntimeError("Local token file is empty")
        return token


def create_app(db_path: str | Path | None = None, founder_token: str | None = None) -> FastAPI:
    directory = Path(os.environ.get("AXIS_STUDIO_DATA", ".axis-studio"))
    token = founder_token or local_token(directory)
    store = Store(db_path or directory / "workspace.sqlite3")
    app = FastAPI(title="AXIS Studio", docs_url=None, redoc_url=None, openapi_url=None)

    @app.exception_handler(NotFound)
    async def not_found(_request, exc):
        return JSONResponse(status_code=404, content={"detail": str(exc)})

    @app.exception_handler(Conflict)
    async def conflict(_request, exc):
        return JSONResponse(status_code=409, content={"detail": str(exc)})

    @app.exception_handler(ValueError)
    async def invalid(_request, exc):
        return JSONResponse(status_code=422, content={"detail": str(exc)})

    def credential(authorization: Annotated[str | None, Header()] = None) -> str:
        if not authorization or not authorization.startswith("Bearer "):
            raise HTTPException(401, "Local credential required")
        return authorization[7:]

    def founder(key: Annotated[str, Depends(credential)]) -> None:
        if not secrets.compare_digest(key, token):
            raise HTTPException(403, "Founder access required")

    def participant(project_id: str, key: Annotated[str, Depends(credential)]) -> str:
        if secrets.compare_digest(key, token):
            return "founder"
        actor = store.agent_actor(key, project_id)
        if not actor:
            raise HTTPException(403, "No access to this project")
        return actor

    human = [Depends(founder)]

    @app.get("/v1/projects", dependencies=human)
    def projects():
        return store.projects()

    @app.post("/v1/projects", dependencies=human)
    def create_project(body: Title):
        return store.create_project(body.title)

    @app.post("/v1/demo", dependencies=human)
    def demo():
        project = store.create_project("The Last Observatory")
        pid = project["id"]
        scene = store.add_node(pid, "scene", pid, "01 · The signal",
                               "An abandoned observatory receives images of a future city.", 250, 100)
        for i, (title, content) in enumerate([
            ("Exterior reveal", "A slow aerial reveal of the observatory at dusk."),
            ("The projection", "A luminous skyline flickers across the control room."),
            ("Recognition", "The astronomer recognizes a familiar landmark."),
        ]):
            shot = store.add_node(pid, "shot", scene["id"], title, content, 530, i * 145)
            if i == 0:
                store.add_asset(pid, shot["id"], "image/png", "Observatory reference", demo_reference_png())
        return store.workspace(pid)["project"]

    @app.get("/v1/projects/{project_id}", dependencies=human)
    def workspace(project_id: str):
        return store.workspace(project_id)

    @app.post("/v1/projects/{project_id}/nodes", dependencies=human)
    def add_node(project_id: str, body: NodeInput):
        return store.add_node(project_id, **body.model_dump())

    @app.patch("/v1/projects/{project_id}/layout", dependencies=human)
    def layout(project_id: str, body: list[Position]):
        return store.layout(project_id, [p.model_dump() for p in body])

    @app.patch("/v1/projects/{project_id}/nodes/{node_id}/parent", dependencies=human)
    def reparent(project_id: str, node_id: str, body: Parent):
        return store.reparent(project_id, node_id, body.parent_id)

    @app.get("/v1/projects/{project_id}/context/{node_id}")
    def context(project_id: str, node_id: str, _actor: Annotated[str, Depends(participant)]):
        return store.context(project_id, node_id)

    @app.get("/v1/projects/{project_id}/versions/{version}", dependencies=human)
    def version(project_id: str, version: int):
        return store.snapshot(project_id, version)

    @app.post("/v1/projects/{project_id}/proposals")
    def propose(project_id: str, body: ProposalInput, actor: Annotated[str, Depends(participant)]):
        return store.propose(project_id, actor=actor, **body.model_dump())

    @app.post("/v1/proposals/{proposal_id}/review", dependencies=human)
    def review(proposal_id: str, body: Review):
        return store.review(proposal_id, body.approve)

    @app.post("/v1/projects/{project_id}/agent-tokens", dependencies=human)
    def grant(project_id: str, body: AgentGrant):
        return {"token": store.issue_agent_token(project_id, body.actor)}

    @app.delete("/v1/projects/{project_id}/agent-tokens", dependencies=human)
    def revoke(project_id: str):
        store.revoke_agents(project_id)
        return {"revoked": True}

    @app.get("/v1/catalog", dependencies=human)
    def catalog():
        return CATALOG

    @app.post("/v1/projects/{project_id}/generations", dependencies=human)
    def generate(project_id: str, body: Generation):
        return store.generate(project_id, **body.model_dump())

    @app.post("/v1/projects/{project_id}/nodes/{node_id}/assets", dependencies=human)
    async def upload(project_id: str, node_id: str, request: Request, name: str = "Imported asset"):
        mime = request.headers.get("content-type", "").split(";")[0]
        if mime not in {"image/png", "image/jpeg", "image/webp", "video/mp4", "video/webm"}:
            raise HTTPException(415, "Unsupported asset type")
        data = bytearray()
        async for chunk in request.stream():
            data.extend(chunk)
            if len(data) > 15 * 1024 * 1024:
                raise HTTPException(413, "Asset exceeds 15 MB")
        signatures = {
            "image/png": data.startswith(b"\x89PNG\r\n\x1a\n"),
            "image/jpeg": data.startswith(b"\xff\xd8\xff"),
            "image/webp": data[:4] == b"RIFF" and data[8:12] == b"WEBP",
            "video/mp4": data[4:8] == b"ftyp",
            "video/webm": data.startswith(b"\x1a\x45\xdf\xa3"),
        }
        if not signatures[mime]:
            raise HTTPException(422, "Asset signature does not match its type")
        return store.add_asset(project_id, node_id, mime, name[:160], bytes(data))

    @app.get("/v1/assets/{asset_id}", dependencies=human)
    def asset(asset_id: str):
        mime, data = store.asset(asset_id)
        return Response(data, media_type=mime, headers={
            "Content-Security-Policy": "default-src 'none'; sandbox",
            "X-Content-Type-Options": "nosniff",
            "Cache-Control": "no-store",
        })

    return app
