"""Small standard-library HTTP API and static asset server."""
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlparse
from uuid import uuid4
import json
import hashlib
import mimetypes
import shutil
import subprocess
import tempfile
import zipfile

from . import store
from .services.architect import plan_architecture
from .services.generator import generate_files, validate_files

STATIC = Path(__file__).parent / "static"
MAX_BODY = 2_000_000


class Handler(BaseHTTPRequestHandler):
    server_version = "InfraGen/0.1"

    def do_GET(self):
        path = urlparse(self.path).path
        if path == "/api/projects":
            with store.connect() as db:
                rows = db.execute("SELECT * FROM projects ORDER BY updated_at DESC").fetchall()
            return self.json([self.summary(store.decode(row)) for row in rows])
        if path.startswith("/api/projects/"):
            parts = path.strip("/").split("/")
            project = self.get_project(parts[2])
            if not project:
                return self.error(404, "Project not found")
            if len(parts) == 4 and parts[3] == "download":
                return self.download(project)
            if len(parts) == 4 and parts[3] == "revisions":
                with store.connect() as db:
                    revisions = db.execute("SELECT revision,digest,created_at FROM artifact_revisions WHERE project_id=? ORDER BY revision DESC", (project["id"],)).fetchall()
                return self.json([dict(row) for row in revisions])
            if len(parts) == 5 and parts[3] == "revisions":
                try:
                    revision_number = int(parts[4])
                except ValueError:
                    return self.error(400, "Revision number must be an integer.")
                with store.connect() as db:
                    row = db.execute("SELECT * FROM artifact_revisions WHERE project_id=? AND revision=?", (project["id"], revision_number)).fetchone()
                    previous = db.execute("SELECT files_json FROM artifact_revisions WHERE project_id=? AND revision=?", (project["id"], revision_number - 1)).fetchone()
                if not row:
                    return self.error(404, "Revision not found")
                files = json.loads(row["files_json"])
                old_files = json.loads(previous["files_json"]) if previous else {}
                changes = {name: {"before": old_files.get(name), "after": content} for name, content in files.items() if old_files.get(name) != content}
                changes.update({name: {"before": content, "after": None} for name, content in old_files.items() if name not in files})
                return self.json({"revision": revision_number, "digest": row["digest"], "created_at": row["created_at"], "changes": changes})
            return self.json(project)
        if path.startswith("/api/"):
            return self.error(404, "API route not found")
        target = (STATIC / ("index.html" if path in ("/", "") else path.lstrip("/"))).resolve()
        if not target.is_relative_to(STATIC.resolve()) or not target.is_file():
            return self.error(404, "Asset not found")
        data = target.read_bytes()
        self.send_response(200)
        self.send_header("Content-Type", mimetypes.guess_type(target.name)[0] or "application/octet-stream")
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def do_post_api(self):
        path = urlparse(self.path).path
        try:
            payload = self.body()
        except ValueError as exc:
            return self.error(400, str(exc))
        if path == "/api/projects":
            name = str(payload.get("name", "")).strip()
            if not name or len(name) > 120:
                return self.error(400, "Project name is required and must be 120 characters or fewer.")
            project_id = str(uuid4())
            timestamp = store.now()
            with store.connect() as db:
                db.execute("INSERT INTO projects(id,name,description,created_at,updated_at) VALUES(?,?,?,?,?)", (project_id, name, str(payload.get("description", ""))[:500], timestamp, timestamp))
                store.record_event(db, project_id, "project.created", {"name": name})
            return self.json(self.get_project(project_id), 201)
        parts = path.strip("/").split("/")
        if len(parts) == 4 and parts[:2] == ["api", "projects"]:
            project = self.get_project(parts[2])
            if not project:
                return self.error(404, "Project not found")
            if parts[3] == "plan":
                requirements = str(payload.get("requirements", "")).strip()
                if not requirements:
                    return self.error(400, "Describe the infrastructure requirements first.")
                if len(requirements) > 12000:
                    return self.error(400, "Requirements must be 12,000 characters or fewer.")
                architecture = plan_architecture(requirements, project["name"])
                self.update(project["id"], requirements=requirements, architecture=architecture, status="planned", validation=None)
                self.event(project["id"], "architecture.planned", {"components": len(architecture["components"])})
                return self.json(self.get_project(project["id"]))
            if parts[3] == "generate":
                if not project.get("architecture"):
                    return self.error(409, "Generate an architecture proposal before Terraform.")
                files = generate_files(project["architecture"], str(payload.get("environment", "production")))
                self.update(project["id"], files=files, status="generated", validation=None)
                self.event(project["id"], "terraform.generated", {"file_count": len(files)})
                return self.json(self.get_project(project["id"]))
        return self.error(404, "API route not found")

    def do_PUT(self):
        path = urlparse(self.path).path
        parts = path.strip("/").split("/")
        if len(parts) != 4 or parts[:2] != ["api", "projects"] or parts[3] != "files":
            return self.error(404, "API route not found")
        try:
            payload = self.body()
        except ValueError as exc:
            return self.error(400, str(exc))
        project = self.get_project(parts[2])
        if not project:
            return self.error(404, "Project not found")
        files = payload.get("files")
        if not isinstance(files, dict) or len(files) > 200:
            return self.error(400, "Files must be an object with at most 200 entries.")
        for name, content in files.items():
            if not isinstance(name, str) or name.startswith(("/", "\\")) or ".." in Path(name).parts or not isinstance(content, str):
                return self.error(400, "File paths and contents are invalid.")
        self.update(project["id"], files=files, status="generated", validation=None)
        self.event(project["id"], "files.updated", {"file_count": len(files)})
        return self.json(self.get_project(project["id"]))

    def do_POST_validate(self, project_id):
        project = self.get_project(project_id)
        if not project:
            return self.error(404, "Project not found")
        if not project.get("files"):
            return self.error(409, "Generate Terraform before validation.")
        result = validate_files(project["files"])
        terraform = shutil.which("terraform")
        if terraform and result["valid"]:
            with tempfile.TemporaryDirectory(prefix="infragen-validate-") as folder:
                root = Path(folder)
                for name, content in project["files"].items():
                    if name.endswith(".tf"):
                        target = (root / name).resolve()
                        if target.is_relative_to(root.resolve()):
                            target.parent.mkdir(parents=True, exist_ok=True)
                            target.write_text(content, encoding="utf-8")
                env = project["files"].get("infrastructure/environments/production/main.tf")
                work = root / "infrastructure" / "environments" / "production"
                if env and work.exists():
                    init = subprocess.run([terraform, "init", "-backend=false", "-input=false", "-no-color"], cwd=work, capture_output=True, text=True, timeout=120)
                    if init.returncode:
                        result["terraform"] = {"available": True, "initialized": False, "provider_validated": False, "output": (init.stdout + init.stderr)[-4000:]}
                        result["note"] = "Terraform is installed, but initialization failed; only structural checks completed."
                    else:
                        proc = subprocess.run([terraform, "validate", "-no-color"], cwd=work, capture_output=True, text=True, timeout=30)
                        result["terraform"] = {"available": True, "initialized": True, "provider_validated": proc.returncode == 0, "returncode": proc.returncode, "output": (proc.stdout + proc.stderr)[-4000:]}
                        result["provider_validated"] = proc.returncode == 0
                        if proc.returncode:
                            result["valid"] = False
                            result["note"] = "Provider-aware Terraform validation failed. See the Terraform output."
        elif not terraform:
            result["terraform"] = {"available": False, "initialized": False, "provider_validated": False}
        self.update(project_id, validation=result, status="validated" if result["valid"] else "validation_failed")
        self.event(project_id, "validation.completed", {"valid": result["valid"]})
        return self.json({"project": self.get_project(project_id), "result": result})

    def do_POST(self):
        path = urlparse(self.path).path
        if path.startswith("/api/projects/") and path.endswith("/validate"):
            return self.do_POST_validate(path.split("/")[3])
        return self.do_post_api()

    def body(self):
        size = int(self.headers.get("Content-Length", 0))
        if size > MAX_BODY:
            raise ValueError("Request body is too large.")
        try:
            result = json.loads(self.rfile.read(size) or b"{}")
        except json.JSONDecodeError as exc:
            raise ValueError("Request body must be valid JSON.") from exc
        if not isinstance(result, dict):
            raise ValueError("Request body must be a JSON object.")
        return result

    def get_project(self, project_id):
        with store.connect() as db:
            row = db.execute("SELECT * FROM projects WHERE id=?", (project_id,)).fetchone()
        return store.decode(row)

    def update(self, project_id, **values):
        columns = {"requirements": "requirements", "architecture": "architecture_json", "files": "files_json", "validation": "validation_json", "status": "status"}
        assignments, params = [], []
        for key, value in values.items():
            column = columns[key]
            assignments.append(f"{column}=?")
            params.append(json.dumps(value) if key in ("architecture", "files", "validation") and value is not None else value)
        assignments.append("updated_at=?")
        params.extend((store.now(), project_id))
        with store.connect() as db:
            db.execute(f"UPDATE projects SET {','.join(assignments)} WHERE id=?", params)
            if "files" in values and values["files"] is not None:
                files_json = json.dumps(values["files"], sort_keys=True, separators=(",", ":"))
                digest = hashlib.sha256(files_json.encode()).hexdigest()
                latest = db.execute("SELECT revision,digest FROM artifact_revisions WHERE project_id=? ORDER BY revision DESC LIMIT 1", (project_id,)).fetchone()
                if not latest or latest["digest"] != digest:
                    revision = (latest["revision"] if latest else 0) + 1
                    db.execute("INSERT INTO artifact_revisions(project_id,revision,files_json,digest,created_at) VALUES(?,?,?,?,?)", (project_id, revision, files_json, digest, store.now()))

    def event(self, project_id, name, details):
        with store.connect() as db:
            store.record_event(db, project_id, name, details)

    def summary(self, project):
        return {key: project[key] for key in ("id", "name", "description", "status", "created_at", "updated_at", "provider")}

    def download(self, project):
        files = project.get("files") or {}
        if not files:
            return self.error(409, "Generate Terraform before downloading.")
        from io import BytesIO
        output = BytesIO()
        with zipfile.ZipFile(output, "w", zipfile.ZIP_DEFLATED) as archive:
            for name, content in files.items():
                archive.writestr(f"{project['name']}/{name}", content)
        data = output.getvalue()
        self.send_response(200)
        self.send_header("Content-Type", "application/zip")
        self.send_header("Content-Disposition", f'attachment; filename="{project["id"][:8]}-infragen.zip"')
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def json(self, value, status=200):
        data = json.dumps(value).encode()
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(data)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(data)

    def error(self, status, message):
        return self.json({"error": message}, status)


def serve(host="127.0.0.1", port=8000):
    store.initialize()
    server = ThreadingHTTPServer((host, port), Handler)
    print(f"InfraGen ready at http://{host}:{port}")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nInfraGen stopped.")
    finally:
        server.server_close()
