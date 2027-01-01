"""Offline acceptance tests for the Studio workspace."""

from fastapi.testclient import TestClient
import pytest
import httpx

from axis_studio.api import create_app
from axis_studio.providers import (
    FalAdapter, GenerationInput, GoogleVeoAdapter, RunwayAdapter, validate_generation,
)


@pytest.fixture
def studio(tmp_path):
    return TestClient(create_app(tmp_path / "studio.sqlite3", "founder"),
                      headers={"Authorization": "Bearer founder"})


def test_workspace_governance_and_restart(studio, tmp_path):
    project = studio.post("/v1/demo").json()
    pid = project["id"]
    workspace = studio.get(f"/v1/projects/{pid}").json()
    shot = next(n for n in workspace["nodes"] if n["kind"] == "shot")
    context = studio.get(f"/v1/projects/{pid}/context/{shot['id']}").json()
    body = {"node_id": shot["id"], "title": "Revised reveal", "content": "A slow dolly.",
            "rationale": "More intimate framing", "base_version": context["context_version"],
            "evidence_refs": ["storyboard:shot-1"]}
    first = studio.post(f"/v1/projects/{pid}/proposals", json=body).json()
    second = studio.post(f"/v1/projects/{pid}/proposals", json=body).json()
    assert studio.get(f"/v1/projects/{pid}/context/{shot['id']}").json()["node"]["title"] == shot["title"]
    assert studio.post(f"/v1/proposals/{first['id']}/review", json={"approve": True}).status_code == 200
    assert studio.post(f"/v1/proposals/{second['id']}/review", json={"approve": True}).status_code == 409
    assert studio.post(f"/v1/proposals/{second['id']}/review", json={"approve": False}).status_code == 200
    reopened = TestClient(create_app(tmp_path / "studio.sqlite3", "founder"),
                          headers={"Authorization": "Bearer founder"})
    saved = reopened.get(f"/v1/projects/{pid}").json()
    assert saved["project"]["version"] == project["version"] + 1
    assert next(n for n in saved["nodes"] if n["id"] == shot["id"])["title"] == "Revised reveal"
    assert any(e["action"] == "proposal.approved" for e in saved["events"])
    old = reopened.get(f"/v1/projects/{pid}/versions/{project['version']}").json()
    assert next(n for n in old["nodes"] if n["id"] == shot["id"])["title"] == shot["title"]


def test_scoped_agent_cannot_approve_or_cross_projects(studio):
    a = studio.post("/v1/demo").json()["id"]
    b = studio.post("/v1/demo").json()["id"]
    shot = studio.get(f"/v1/projects/{a}").json()["nodes"][-1]
    token = studio.post(f"/v1/projects/{a}/agent-tokens", json={"actor": "Codex"}).json()["token"]
    headers = {"Authorization": f"Bearer {token}"}
    ctx = studio.get(f"/v1/projects/{a}/context/{shot['id']}", headers=headers).json()
    assert studio.get(f"/v1/projects/{b}/context/{shot['id']}", headers=headers).status_code == 403
    assert studio.get(f"/v1/projects/{a}", headers=headers).status_code == 403
    proposal = studio.post(f"/v1/projects/{a}/proposals", headers=headers, json={
        "node_id": shot["id"], "title": "Agent idea", "content": "New shot",
        "rationale": "Improve pacing", "base_version": ctx["context_version"],
    }).json()
    assert studio.post(f"/v1/proposals/{proposal['id']}/review", headers=headers,
                       json={"approve": True}).status_code == 403
    studio.delete(f"/v1/projects/{a}/agent-tokens")
    assert studio.get(f"/v1/projects/{a}/context/{shot['id']}", headers=headers).status_code == 403
    assert TestClient(studio.app).get("/v1/projects").status_code == 401


def test_graph_and_offline_generation(studio):
    pid = studio.post("/v1/demo").json()["id"]
    ws = studio.get(f"/v1/projects/{pid}").json()
    scene, shot = ws["nodes"][:2]
    source = ws["assets"][0]["id"]
    assert studio.post(f"/v1/projects/{pid}/nodes", json={
        "kind": "shot", "parent_id": pid, "title": "Invalid",
    }).status_code == 404
    assert studio.patch(f"/v1/projects/{pid}/layout", json=[
        {"id": shot["id"], "x": 123, "y": 456},
    ]).status_code == 200
    assert studio.patch(f"/v1/projects/{pid}/nodes/{shot['id']}/parent",
                        json={"parent_id": scene["id"]}).status_code == 200
    for entry in studio.get("/v1/catalog").json():
        result = studio.post(f"/v1/projects/{pid}/generations", json={
            "node_id": shot["id"], "provider": entry["provider"], "model": entry["model"],
            "duration": entry["durations"][0], "prompt": "Slow reveal", "source_asset_id": source,
        })
        assert result.status_code == 200
        assert result.json()["status"] == "simulated"
        asset = studio.get("/v1/assets/" + result.json()["asset_id"])
        assert asset.headers["content-type"].startswith("image/png")
    assert studio.post(f"/v1/projects/{pid}/generations", json={
        "node_id": shot["id"], "provider": "unknown", "model": "bad", "duration": 5, "prompt": "x",
        "source_asset_id": source,
    }).status_code == 422
    assert studio.post(f"/v1/projects/{pid}/nodes/{shot['id']}/assets",
                       content=b"not png", headers={"Content-Type": "image/png",
                       "Authorization": "Bearer founder"}).status_code == 422
    saved = studio.get(f"/v1/projects/{pid}").json()
    assert next(n for n in saved["nodes"] if n["id"] == shot["id"])["x"] == 123


def test_provider_contracts():
    item = GenerationInput("A slow reveal", "data:image/png;base64,YWJj", "gen4_turbo", 5)
    runway = RunwayAdapter()
    assert runway.submission(item).body["promptText"] == item.prompt
    assert runway.update({"id": "task", "status": "SUCCEEDED", "output": ["https://example.test/v.mp4"]}).status == "succeeded"
    assert runway.poll("task").method == "GET"
    google = GoogleVeoAdapter()
    veo_item = GenerationInput(item.prompt, item.image_uri, "veo-3.1-generate-001", 4)
    assert google.submission(veo_item, "project", "us-central1").body["instances"][0]["image"]["bytesBase64Encoded"] == "YWJj"
    assert google.update({"name": "operation", "done": False}).status == "running"
    assert google.update({"name": "operation", "done": True, "response": {"videos": [
        {"gcsUri": "gs://bucket/output.mp4"}]}}).outputs == ("gs://bucket/output.mp4",)
    fal = FalAdapter()
    model = "fal-ai/kling-video/v3/standard/image-to-video"
    fal_item = GenerationInput(item.prompt, item.image_uri, model, 5)
    assert fal.submission(fal_item).url.endswith(model)
    assert fal.update({"status": "IN_QUEUE"}, "id").status == "queued"
    assert fal.result_update({"video": {"url": "https://example.test/v.mp4"}}, "id").status == "succeeded"
    with pytest.raises(ValueError):
        validate_generation("fal", "arbitrary/model", 5)


def test_wire_contracts_with_mock_http():
    item = GenerationInput("Slow reveal", "data:image/png;base64,YWJj", "gen4_turbo", 5)
    runway = RunwayAdapter()
    responses = iter([
        {"id": "task-1"},
        {"id": "task-1", "status": "SUCCEEDED", "output": ["https://example.test/clip.mp4"]},
    ])

    def handle(request):
        assert request.headers["X-Runway-Version"] == "2024-11-06"
        return httpx.Response(200, json=next(responses))

    with httpx.Client(transport=httpx.MockTransport(handle)) as client:
        submit = runway.submission(item)
        response = client.request(submit.method, submit.url, json=submit.body, headers=submit.headers)
        job = runway.submitted(response.json())
        poll = runway.poll(job.reference)
        response = client.request(poll.method, poll.url, headers=poll.headers)
        assert runway.update(response.json()).outputs == ("https://example.test/clip.mp4",)

    assert GoogleVeoAdapter().submitted({"name": "operation-1"}).reference == "operation-1"
    assert FalAdapter().submitted({"request_id": "request-1"}).reference == "request-1"
