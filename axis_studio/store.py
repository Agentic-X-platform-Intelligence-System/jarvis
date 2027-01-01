"""Transactional local project storage for the Studio workspace."""

from contextlib import contextmanager
from datetime import datetime, timezone
from pathlib import Path
import json
import hashlib
import secrets
import sqlite3
import struct
import zlib
import math
from uuid import uuid4

from .providers import validate_generation


class NotFound(Exception):
    """A requested project resource does not exist."""


class Conflict(Exception):
    """A requested transition conflicts with current state."""


def uid() -> str:
    return str(uuid4())


def now() -> str:
    return datetime.now(timezone.utc).isoformat()


def demo_reference_png() -> bytes:
    """Draw an original local reference frame without external image libraries."""
    width, height = 640, 360
    pixels = bytearray()
    for y in range(height):
        pixels.append(0)
        for x in range(width):
            t = y / height
            color = (int(15 + 75 * t), int(25 + 57 * t), int(45 + 38 * t))
            if (x - 490) ** 2 + (y - 116) ** 2 < 19 ** 2:
                color = (238, 179, 109)
            if y > 231 + 13 * math.sin(x / 51) + 7 * math.sin(x / 23):
                color = (40, 51, 70)
            if y > 269 + 11 * math.sin(x / 63):
                color = (21, 31, 47)
            if 293 <= x <= 389 and 190 <= y <= 255:
                color = (31, 41, 57)
            if y <= 191 and ((x - 341) / 52) ** 2 + ((y - 191) / 49) ** 2 <= 1:
                color = (54, 65, 81)
                if abs(x - (330 + (191 - y) * .22)) < 4:
                    color = (26, 36, 52)
            if 197 <= y <= 217 and any(a <= x <= a + 5 for a in (304, 319, 360, 375)):
                color = (235, 166, 94)
            pixels.extend(color)

    def chunk(kind, data):
        return struct.pack(">I", len(data)) + kind + data + struct.pack(">I", zlib.crc32(kind + data) & 0xffffffff)

    return (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">2I5B", width, height, 8, 2, 0, 0, 0))
            + chunk(b"IDAT", zlib.compress(bytes(pixels))) + chunk(b"IEND", b""))


class Store:
    def __init__(self, path: str | Path):
        self.path = Path(path)
        self.path.parent.mkdir(parents=True, exist_ok=True)
        with self.connect() as db:
            db.executescript("""
            CREATE TABLE IF NOT EXISTS projects(
                id TEXT PRIMARY KEY, title TEXT NOT NULL, version INTEGER NOT NULL,
                created_at TEXT NOT NULL);
            CREATE TABLE IF NOT EXISTS nodes(
                id TEXT PRIMARY KEY, project_id TEXT NOT NULL REFERENCES projects(id),
                kind TEXT NOT NULL, parent_id TEXT NOT NULL, title TEXT NOT NULL,
                content TEXT NOT NULL, x REAL NOT NULL, y REAL NOT NULL);
            CREATE TABLE IF NOT EXISTS proposals(
                id TEXT PRIMARY KEY, project_id TEXT NOT NULL REFERENCES projects(id),
                node_id TEXT NOT NULL REFERENCES nodes(id), title TEXT NOT NULL,
                content TEXT NOT NULL, rationale TEXT NOT NULL, actor TEXT NOT NULL,
                base_version INTEGER NOT NULL, status TEXT NOT NULL, created_at TEXT NOT NULL,
                evidence_refs TEXT NOT NULL);
            CREATE TABLE IF NOT EXISTS events(
                id TEXT PRIMARY KEY, project_id TEXT NOT NULL REFERENCES projects(id),
                action TEXT NOT NULL, actor TEXT NOT NULL, version INTEGER NOT NULL,
                detail TEXT NOT NULL, created_at TEXT NOT NULL);
            CREATE TABLE IF NOT EXISTS assets(
                id TEXT PRIMARY KEY, project_id TEXT NOT NULL REFERENCES projects(id),
                node_id TEXT NOT NULL REFERENCES nodes(id), mime TEXT NOT NULL,
                name TEXT NOT NULL, data BLOB NOT NULL, created_at TEXT NOT NULL);
            CREATE TABLE IF NOT EXISTS jobs(
                id TEXT PRIMARY KEY, project_id TEXT NOT NULL REFERENCES projects(id),
                node_id TEXT NOT NULL REFERENCES nodes(id), provider TEXT NOT NULL,
                model TEXT NOT NULL, duration INTEGER NOT NULL, prompt TEXT NOT NULL,
                status TEXT NOT NULL, asset_id TEXT NOT NULL REFERENCES assets(id),
                created_at TEXT NOT NULL, source_asset_id TEXT REFERENCES assets(id));
            CREATE TABLE IF NOT EXISTS agent_tokens(
                digest TEXT PRIMARY KEY, project_id TEXT NOT NULL REFERENCES projects(id),
                actor TEXT NOT NULL, created_at TEXT NOT NULL);
            CREATE TABLE IF NOT EXISTS snapshots(
                project_id TEXT NOT NULL REFERENCES projects(id), version INTEGER NOT NULL,
                actor TEXT NOT NULL, payload TEXT NOT NULL, created_at TEXT NOT NULL,
                PRIMARY KEY(project_id, version));
            """)

    @contextmanager
    def connect(self, write: bool = False):
        db = sqlite3.connect(self.path, timeout=10)
        db.row_factory = sqlite3.Row
        db.execute("PRAGMA foreign_keys=ON")
        try:
            if write:
                db.execute("BEGIN IMMEDIATE")
            yield db
            db.commit()
        except BaseException:
            db.rollback()
            raise
        finally:
            db.close()

    @staticmethod
    def project(db, project_id):
        row = db.execute("SELECT * FROM projects WHERE id=?", (project_id,)).fetchone()
        if not row:
            raise NotFound("Project not found")
        return dict(row)

    @staticmethod
    def node(db, project_id, node_id):
        row = db.execute("SELECT * FROM nodes WHERE id=? AND project_id=?",
                         (node_id, project_id)).fetchone()
        if not row:
            raise NotFound("Node not found in project")
        return dict(row)

    def event(self, db, project_id, action, actor, detail, bump=False):
        if bump:
            db.execute("UPDATE projects SET version=version+1 WHERE id=?", (project_id,))
        version = self.project(db, project_id)["version"]
        db.execute("INSERT INTO events VALUES(?,?,?,?,?,?,?)",
                   (uid(), project_id, action, actor, version, detail, now()))
        if bump or action == "project.created":
            snapshot = {
                "project": self.project(db, project_id),
                "nodes": [dict(r) for r in db.execute(
                    "SELECT * FROM nodes WHERE project_id=? ORDER BY rowid", (project_id,))],
            }
            db.execute("INSERT INTO snapshots VALUES(?,?,?,?,?)",
                       (project_id, version, actor, json.dumps(snapshot), now()))

    def snapshot(self, project_id, version):
        with self.connect() as db:
            row = db.execute("SELECT payload FROM snapshots WHERE project_id=? AND version=?",
                             (project_id, version)).fetchone()
            if not row:
                raise NotFound("Context version not found")
            return json.loads(row["payload"])

    def projects(self):
        with self.connect() as db:
            return [dict(r) for r in db.execute("SELECT * FROM projects ORDER BY created_at DESC")]

    def create_project(self, title):
        with self.connect(True) as db:
            project_id = uid()
            db.execute("INSERT INTO projects VALUES(?,?,1,?)", (project_id, title, now()))
            self.event(db, project_id, "project.created", "founder", title)
            return self.project(db, project_id)

    def workspace(self, project_id):
        with self.connect() as db:
            project = self.project(db, project_id)
            result = {"project": project}
            for table in ("nodes", "proposals", "events", "jobs"):
                result[table] = [dict(r) for r in db.execute(
                    f"SELECT * FROM {table} WHERE project_id=? ORDER BY rowid", (project_id,))]
            result["assets"] = [dict(r) for r in db.execute(
                "SELECT id,project_id,node_id,mime,name,created_at FROM assets WHERE project_id=?",
                (project_id,))]
            return result

    def add_node(self, project_id, kind, parent_id, title, content, x, y):
        with self.connect(True) as db:
            self.project(db, project_id)
            if kind == "scene":
                if parent_id != project_id:
                    raise Conflict("Scenes must belong to the project")
            elif kind == "shot":
                if self.node(db, project_id, parent_id)["kind"] != "scene":
                    raise Conflict("Shots must belong to a scene")
            else:
                raise Conflict("Unsupported node kind")
            node_id = uid()
            db.execute("INSERT INTO nodes VALUES(?,?,?,?,?,?,?,?)",
                       (node_id, project_id, kind, parent_id, title, content, x, y))
            self.event(db, project_id, "node.created", "founder", title, True)
            return self.node(db, project_id, node_id)

    def layout(self, project_id, positions):
        with self.connect(True) as db:
            self.project(db, project_id)
            for p in positions:
                self.node(db, project_id, p["id"])
                db.execute("UPDATE nodes SET x=?,y=? WHERE id=? AND project_id=?",
                           (p["x"], p["y"], p["id"], project_id))
        return {"saved": True}

    def reparent(self, project_id, node_id, parent_id):
        with self.connect(True) as db:
            node = self.node(db, project_id, node_id)
            if node["kind"] == "scene" and parent_id != project_id:
                raise Conflict("Scenes must belong to the project")
            if node["kind"] == "shot" and self.node(db, project_id, parent_id)["kind"] != "scene":
                raise Conflict("Shots must belong to a scene")
            db.execute("UPDATE nodes SET parent_id=? WHERE id=?", (parent_id, node_id))
            self.event(db, project_id, "node.relinked", "founder", node_id, True)
        return {"saved": True}

    def context(self, project_id, node_id):
        with self.connect() as db:
            project = self.project(db, project_id)
            node = self.node(db, project_id, node_id)
            return {"project": project, "node": node, "context_version": project["version"],
                    "generated_at": now(), "source": "approved workspace"}

    def issue_agent_token(self, project_id, actor):
        with self.connect(True) as db:
            self.project(db, project_id)
            token = secrets.token_urlsafe(32)
            digest = hashlib.sha256(token.encode()).hexdigest()
            db.execute("INSERT INTO agent_tokens VALUES(?,?,?,?)", (digest, project_id, actor, now()))
            self.event(db, project_id, "agent.granted", "founder", actor)
            return token

    def agent_actor(self, token, project_id):
        digest = hashlib.sha256(token.encode()).hexdigest()
        with self.connect() as db:
            row = db.execute("SELECT actor FROM agent_tokens WHERE digest=? AND project_id=?",
                             (digest, project_id)).fetchone()
            return row["actor"] if row else None

    def revoke_agents(self, project_id):
        with self.connect(True) as db:
            self.project(db, project_id)
            db.execute("DELETE FROM agent_tokens WHERE project_id=?", (project_id,))
            self.event(db, project_id, "agent.revoked", "founder", "All project tokens")

    def propose(self, project_id, node_id, title, content, rationale, actor, base_version, evidence_refs):
        with self.connect(True) as db:
            project = self.project(db, project_id)
            self.node(db, project_id, node_id)
            if project["version"] != base_version:
                raise Conflict("Context changed. Retrieve the latest version before proposing.")
            proposal_id = uid()
            db.execute("INSERT INTO proposals VALUES(?,?,?,?,?,?,?,?,?,?,?)",
                       (proposal_id, project_id, node_id, title, content, rationale, actor,
                        base_version, "pending", now(), json.dumps(evidence_refs)))
            self.event(db, project_id, "proposal.created", actor, proposal_id)
            return {"id": proposal_id, "status": "pending"}

    def review(self, proposal_id, approve):
        with self.connect(True) as db:
            row = db.execute("SELECT * FROM proposals WHERE id=?", (proposal_id,)).fetchone()
            if not row:
                raise NotFound("Proposal not found")
            if row["status"] != "pending":
                raise Conflict("Proposal was already reviewed")
            project_id = row["project_id"]
            if approve and self.project(db, project_id)["version"] != row["base_version"]:
                raise Conflict("Proposal is stale. Reject it and submit against current context.")
            status = "approved" if approve else "rejected"
            if approve:
                db.execute("UPDATE nodes SET title=?,content=? WHERE id=? AND project_id=?",
                           (row["title"], row["content"], row["node_id"], project_id))
            db.execute("UPDATE proposals SET status=? WHERE id=?", (status, proposal_id))
            self.event(db, project_id, "proposal." + status, "founder", proposal_id, approve)
            return {"id": proposal_id, "status": status}

    def add_asset(self, project_id, node_id, mime, name, data):
        with self.connect(True) as db:
            self.node(db, project_id, node_id)
            asset_id = uid()
            db.execute("INSERT INTO assets VALUES(?,?,?,?,?,?,?)",
                       (asset_id, project_id, node_id, mime, name, data, now()))
            self.event(db, project_id, "asset.imported", "founder", asset_id)
            return {"id": asset_id}

    def asset(self, asset_id):
        with self.connect() as db:
            row = db.execute("SELECT mime,data FROM assets WHERE id=?", (asset_id,)).fetchone()
            if not row:
                raise NotFound("Asset not found")
            return row["mime"], row["data"]

    def generate(self, project_id, node_id, provider, model, duration, prompt, source_asset_id):
        validate_generation(provider, model, duration)
        with self.connect(True) as db:
            if self.node(db, project_id, node_id)["kind"] != "shot":
                raise Conflict("Generation requires a shot")
            source = db.execute("SELECT mime,data FROM assets WHERE id=? AND project_id=?",
                                (source_asset_id, project_id)).fetchone()
            if not source or source["mime"] not in ("image/png", "image/jpeg"):
                raise Conflict("Select a PNG or JPEG reference from this project")
            asset_id, job_id = uid(), uid()
            db.execute("INSERT INTO assets VALUES(?,?,?,?,?,?,?)",
                       (asset_id, project_id, node_id, source["mime"], "Simulated preview",
                        source["data"], now()))
            db.execute("INSERT INTO jobs VALUES(?,?,?,?,?,?,?,?,?,?,?)",
                       (job_id, project_id, node_id, provider, model, duration, prompt,
                        "simulated", asset_id, now(), source_asset_id))
            self.event(db, project_id, "generation.simulated", "founder", job_id)
            return {"id": job_id, "asset_id": asset_id, "status": "simulated"}
