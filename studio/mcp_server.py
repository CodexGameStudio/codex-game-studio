"""Read-only game studio tools over MCP stdio. Run with python -I -B."""

import base64
import json
import os
import re
import stat
import sys
import time
from collections import deque
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
MODERN = "2026-07-28"
LEGACY = ("2025-11-25", "2025-06-18", "2025-03-26", "2024-11-05")
INFO = {"name": "game_studio", "version": "1.0.0"}
CAPABILITIES = {"tools": {}}
PREFIX = "io.modelcontextprotocol/"
MAX_LINE = 256 * 1024
MAX_IMAGE = 2 * 1024 * 1024
MAX_TEXT = 8000
TEXT = {".log", ".txt", ".csv", ".xml", ".json"}
IMAGES = {
    ".png": ("image/png", b"\x89PNG\r\n\x1a\n"),
    ".jpeg": ("image/jpeg", b"\xff\xd8\xff"),
    ".jpg": ("image/jpeg", b"\xff\xd8\xff"),
}


def tool(name, description, properties=None, required=None):
    return {
        "name": name,
        "description": description,
        "inputSchema": {
            "type": "object",
            "properties": properties or {},
            "required": required or [],
            "additionalProperties": False,
        },
        "annotations": {"readOnlyHint": True, "destructiveHint": False, "openWorldHint": False},
    }


TOOLS = [
    tool(
        "project_status",
        "Show the configured project, engine, check names and pipelines. Does not run them.",
    ),
    tool("latest_report", "Get the most recent local result, step failures, logs and evidence paths."),
    tool(
        "read_evidence",
        "Read a reported image or the tail of a text artifact. Defaults to the latest run.",
        {
            "path": {"type": "string", "description": "Relative path listed in the report."},
            "run_id": {
                "type": "string",
                "description": "Pin the run while a newer one may be finishing.",
            },
            "max_chars": {"type": "integer", "minimum": 1, "maximum": MAX_TEXT, "default": 3000},
        },
        ["path"],
    ),
]


class ToolError(Exception):
    """Safe message for a recoverable error."""


def validate_path(value, single=False):
    if not isinstance(value, str) or len(value) > 512:
        raise ToolError("Invalid evidence name.")
    parts = value.split("/")
    if single and len(parts) != 1:
        raise ToolError("Invalid run ID.")
    for part in parts:
        if (
            not re.fullmatch(r"[A-Za-z0-9_][A-Za-z0-9_. -]{0,190}", part)
            or part.endswith((".", " "))
            or re.fullmatch(r"(?i)CON|PRN|AUX|NUL|(?:LPT|COM)[0-9]", part.split(".")[0].rstrip())
        ):
            raise ToolError("Use an exact relative path or run ID from the report.")
    return value


def checked_file(relative):
    """Only fixed internal paths and previously validated report members reach here."""
    path = ROOT
    for part in relative.split("/"):
        path /= part
        info = path.lstat()
        if (
            stat.S_ISLNK(info.st_mode)
            or getattr(info, "st_file_attributes", 0) & stat.FILE_ATTRIBUTE_REPARSE_POINT
        ):
            raise ToolError("Linked artifacts are not available.")
    if not stat.S_ISREG(info.st_mode) or info.st_nlink != 1 or not path.resolve().is_relative_to(ROOT):
        raise ToolError("Not a regular project file.")
    return path, info


def read_local(relative, limit, tail=False):
    path, info = checked_file(relative)
    with path.open("rb") as stream:
        opened = os.fstat(stream.fileno())
        if not os.path.samestat(info, opened):
            raise ToolError("Artifact changed during access. Retry after the run completes.")
        if tail:
            stream.seek(max(0, opened.st_size - limit))
        data = stream.read(limit + 1)
    if len(data) > limit:
        raise ToolError("Artifact exceeds the size limit. Create a smaller preview.")
    return data


def load_json(path):
    result = json.loads(read_local(path, 1024 * 1024).decode("utf-8-sig"))
    if not isinstance(result, dict):
        raise ToolError("Expected a JSON object.")
    return result


def clean(text):
    text = re.sub(r"\x1b\[[0-9;]*[A-Za-z]|[\x00-\x08\x0b-\x1f\x7f]", "", text)
    text = re.sub(r"(?i)\bBearer\s+\S+", "Bearer [redacted]", text)
    return re.sub(
        r"""(?i)(["']?(?:password|api[_-]?key|token|secret)["']?\s*[:=]\s*)(?:"[^"\n]*"|'[^'\n]*'|[^\s,]+)""",
        r"\1[redacted]",
        text,
    )


def select(data, keys):
    result = {}
    for key in keys.split():
        if key in data:
            value = data[key]
            if isinstance(value, str):
                result[key] = clean(value)[:240]
            elif isinstance(value, (int, float)) or value is None:
                result[key] = value
    return result


def project_status():
    config = load_json("studio.json")
    result = select(config, "name workspace phase engine candidate revision")
    for field in ("commands", "pipelines"):
        names = config.get(field, {})
        if not isinstance(names, dict):
            raise ToolError("Invalid studio.json. Check the command and pipeline maps.")
        result[field] = [clean(name)[:80] for name in sorted(names)[:48]]
    return result


def listed_paths(step):
    evidence = step.get("evidence") or []
    if not isinstance(evidence, list):
        raise ToolError("Invalid evidence list.")
    for field, names in (("log", [step.get("log")]), ("evidence", evidence)):
        for name in names:
            if not isinstance(name, str) or not name:
                continue
            try:
                name = validate_path(name.replace("\\", "/"))
            except ToolError:
                continue
            if Path(name).suffix.lower() in TEXT | IMAGES.keys():
                yield field, name


def latest_report():
    try:
        report = load_json(".studio/latest.json")
    except FileNotFoundError:
        return {"status": "no_report", "message": "No local check has published a report yet."}
    result = select(report, "run_id name engine target status elapsed_sec")
    result["steps"] = []
    steps = report["steps"]
    for step in steps[:24]:
        data = select(step, "name status exit_code elapsed_sec reason")
        for key, path in listed_paths(step):
            if key == "log":
                data["log"] = path
            elif len(data.setdefault("evidence", [])) < 12:
                data["evidence"].append(path)
        result["steps"].append(data)
    if len(steps) > 24:
        result["additional_steps"] = len(steps) - 24
    return result


def read_evidence(args):
    path = validate_path(args.get("path"))
    chars = args.get("max_chars", 3000)
    if type(chars) is not int or not 1 <= chars <= MAX_TEXT:
        raise ToolError("max_chars must be an integer between 1 and 8000.")
    run_id = args["run_id"] if "run_id" in args else load_json(".studio/latest.json")["run_id"]
    folder = ".studio/runs/" + validate_path(run_id, single=True) + "/"
    report = load_json(folder + "report.json")
    if report["run_id"] != run_id or not any(
        name == path for step in report["steps"] for _, name in listed_paths(step)
    ):
        raise ToolError("Artifact is not listed in that run.")
    suffix = Path(path).suffix.lower()
    if suffix in IMAGES:
        mime, magic = IMAGES[suffix]
        data = read_local(folder + path, MAX_IMAGE)
        if not data.startswith(magic):
            raise ToolError("Image signature does not match its extension.")
        return {"type": "image", "mimeType": mime, "data": base64.b64encode(data).decode("ascii")}
    data = read_local(folder + path, chars * 4, tail=True)
    return {"type": "text", "text": clean(data.decode("utf-8", errors="replace"))[-chars:]}


def call_tool(name, args):
    try:
        schema = next(t for t in TOOLS if t["name"] == name)["inputSchema"]
        if not isinstance(args, dict) or args.keys() - schema["properties"].keys():
            raise ToolError("Unexpected tool arguments.")
        if name == "read_evidence":
            block = read_evidence(args)
        else:
            result = project_status() if name == "project_status" else latest_report()
            block = {"type": "text", "text": json.dumps(result, ensure_ascii=False, allow_nan=False)}
        return {"content": [block], "isError": False}
    except ToolError as error:
        message = str(error)
    except (OSError, KeyError, TypeError, ValueError, AttributeError, RecursionError):
        message = "Missing or invalid local project data. Check studio.json and the selected run."
    return {"content": [{"type": "text", "text": message}], "isError": True}


def error(request_id, code, message, data=None):
    details = {"code": code, "message": message}
    if data is not None:
        details["data"] = data
    return {"jsonrpc": "2.0", "id": request_id, "error": details}


class Server:
    def __init__(self, info=INFO, tools=TOOLS, handler=call_tool):
        self.info = info
        self.tools = tools
        self.handler = handler
        self.legacy = False
        self.calls = deque()

    def request(self, request):
        if (
            not isinstance(request, dict)
            or request.get("jsonrpc") != "2.0"
            or not isinstance(request.get("method"), str)
        ):
            return error(None, -32600, "Invalid request")
        if "id" not in request:
            return None  # Notifications are never answered.
        rid = request["id"]
        if type(rid) not in (str, int):
            return error(None, -32600, "Invalid ID")
        method = request["method"]
        params = request.get("params", {})
        if not isinstance(params, dict) or not isinstance(params.get("_meta", {}), dict):
            return error(rid, -32602, "Invalid parameters")
        meta = params.get("_meta", {})
        version = meta.get(PREFIX + "protocolVersion")
        modern = version is not None or method == "server/discover"
        if modern:
            if version is None or not isinstance(meta.get(PREFIX + "clientCapabilities"), dict):
                return error(rid, -32602, "Missing MCP metadata")
            if version != MODERN:
                return error(
                    rid,
                    -32022,
                    "Unsupported protocol version",
                    {"supported": [MODERN, *LEGACY], "requested": version},
                )
        elif not self.legacy and method not in ("initialize", "ping"):
            return error(rid, -32602, "Missing MCP metadata or legacy handshake")

        if method == "initialize" and not modern:
            version = params.get("protocolVersion")
            self.legacy = True
            result = {
                "serverInfo": self.info,
                "capabilities": CAPABILITIES,
                "protocolVersion": version if version in LEGACY else LEGACY[0],
            }
        elif method == "server/discover":
            result = {"supportedVersions": [MODERN, *LEGACY], "capabilities": CAPABILITIES}
        elif method == "ping":
            result = {}
        elif method == "tools/list":
            result = {"tools": self.tools}
        elif method == "tools/call":
            name = params.get("name")
            if not any(t["name"] == name for t in self.tools):
                return error(rid, -32602, "Unknown tool")
            args = params.get("arguments", {})
            if not isinstance(args, dict):
                return error(rid, -32602, "Invalid tool arguments")
            now = time.monotonic()
            while self.calls and now - self.calls[0] >= 1:
                self.calls.popleft()
            if len(self.calls) >= 32:
                return error(rid, -32603, "Too many calls. Retry after one second.")
            self.calls.append(now)
            result = self.handler(name, args)
        else:
            return error(rid, -32601, "Method not found")
        if modern:
            if method in ("server/discover", "tools/list"):
                result.update({"ttlMs": 60_000, "cacheScope": "public"})
            result = {**result, "resultType": "complete", "_meta": {PREFIX + "serverInfo": self.info}}
        return {"jsonrpc": "2.0", "id": rid, "result": result}


def serve(info=INFO, tools=TOOLS, handler=call_tool):
    server = Server(info, tools, handler)
    stream = sys.stdin.buffer
    while line := stream.readline(MAX_LINE + 1):
        if len(line) > MAX_LINE:
            while line and not line.endswith(b"\n"):
                line = stream.readline(MAX_LINE + 1)
            reply = error(None, -32600, "Message too large")
        else:
            try:
                reply = server.request(json.loads(line.decode("utf-8")))
            except (RecursionError, ValueError):
                reply = error(None, -32700, "Parse error")
        if reply is not None:
            # ASCII JSON is UTF-8 and is independent of the Windows console code page.
            sys.stdout.buffer.write(json.dumps(reply, separators=(",", ":")).encode("ascii") + b"\n")
            sys.stdout.buffer.flush()


if __name__ == "__main__":
    serve()
