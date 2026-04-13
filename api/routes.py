"""
NexusMind - API Routes
All HTTP route handlers for the NexusMind server.
"""

import json
import uuid
import os
from http.server import BaseHTTPRequestHandler
from typing import Dict, Any, Tuple
from urllib.parse import unquote_plus

from .config import config, WORKSPACE_DIR
from .sessions import Session
from .memory import MemoryStore
from .skills import SkillManager, install_builtin_skills
from .agent import Agent
from .streaming import stream_manager
from .helpers import (
    json_response, html_response, file_response, sse_response,
    parse_cookies, parse_query_string, read_request_body, mask_credentials
)


# Global instances
memory_store = MemoryStore()
skill_manager = SkillManager()
main_agent = Agent("main")


def handle_route(handler: BaseHTTPRequestHandler, method: str, path: str) -> Tuple[bytes, int, Dict[str, str]]:
    """Route a request to the appropriate handler."""
    # Parse query string
    query = {}
    if '?' in path:
        path, qs = path.split('?', 1)
        query = parse_query_string(qs)

    path = unquote_plus(path)

    # CORS preflight
    if method == "OPTIONS":
        return json_response({}, 200, {
            "Access-Control-Allow-Origin": "*",
            "Access-Control-Allow-Methods": "GET, POST, PUT, DELETE, OPTIONS",
            "Access-Control-Allow-Headers": "Content-Type, Authorization",
        })

    # API routes
    if path == "/" or path == "/index.html":
        return handle_index(handler)

    # Static files
    if path.startswith("/static/"):
        return handle_static(path)

    # API endpoints
    if path == "/api/health":
        return json_response({
            "status": "ok",
            "version": "1.0.0",
            "uptime": "running",
            "agents": len(main_agent.tasks),
            "sessions": len(Session.list_all()),
            "skills": len(skill_manager.list_skills()),
            "memories": len(memory_store.get_all_memories())
        })

    if path == "/api/config" and method == "GET":
        return json_response(config.to_dict())

    if path == "/api/config" and method == "POST":
        body = json.loads(read_request_body(handler))
        for key, value in body.items():
            config.set(key, value)
        return json_response({"status": "updated", "config": config.to_dict()})

    # Sessions
    if path == "/api/sessions" and method == "GET":
        search = query.get("q", "")
        if search:
            sessions = Session.search(search)
        else:
            sessions = Session.list_all()
        return json_response({"sessions": sessions})

    if path == "/api/sessions" and method == "POST":
        body = json.loads(read_request_body(handler))
        session = Session(
            title=body.get("title", "New Session"),
            session_id=body.get("id")
        )
        if body.get("system_prompt"):
            session.system_prompt = body["system_prompt"]
        if body.get("provider"):
            session.metadata["provider"] = body["provider"]
        if body.get("model"):
            session.metadata["model"] = body["model"]
        session.save()
        return json_response({"session": session.to_dict()})

    if path.startswith("/api/sessions/") and method == "GET":
        session_id = path.split("/")[-1]
        session = Session.load(session_id)
        if session:
            return json_response({"session": session.to_dict()})
        return json_response({"error": "Session not found"}, 404)

    if path.startswith("/api/sessions/") and method == "DELETE":
        session_id = path.split("/")[-1]
        if Session.delete(session_id):
            return json_response({"status": "deleted"})
        return json_response({"error": "Session not found"}, 404)

    if path.startswith("/api/sessions/") and path.endswith("/messages") and method == "POST":
        session_id = path.split("/")[3]
        body = json.loads(read_request_body(handler))
        session = Session.load(session_id)
        if not session:
            return json_response({"error": "Session not found"}, 404)

        message = body.get("message", "")
        provider = body.get("provider", config.default_provider)
        model = body.get("model", config.default_model)

        agent = Agent("main", provider, model)
        response = agent.chat(message, session)

        return json_response({
            "response": response,
            "session": session.to_dict()
        })

    # Chat with streaming
    if path == "/api/chat" and method == "POST":
        body = json.loads(read_request_body(handler))
        session_id = body.get("session_id", "")
        message = body.get("message", "")

        session = Session.load(session_id) if session_id else Session()
        if not session_id:
            session.save()

        provider = body.get("provider", config.default_provider)
        model = body.get("model", config.default_model)

        agent = Agent("main", provider, model)

        # Start streaming
        stream_id = str(uuid.uuid4())[:8]
        stream = stream_manager.create_stream(stream_id)

        def run_chat():
            try:
                stream.send("start", {"session_id": session.id})
                response = agent.chat(message, session)
                stream.send("message", {
                    "role": "assistant",
                    "content": response,
                    "session_id": session.id
                })
                stream.send("done", {"session_id": session.id})
            except Exception as e:
                stream.send("error", {"message": str(e)})
            finally:
                stream_manager.remove_stream(stream_id)

        import threading
        thread = threading.Thread(target=run_chat, daemon=True)
        thread.start()

        return json_response({"stream_id": stream_id, "session_id": session.id})

    if path.startswith("/api/stream/") and method == "GET":
        stream_id = path.split("/")[-1]
        return handle_sse(handler, stream_id)

    # Memory
    if path == "/api/memory" and method == "GET":
        search = query.get("q", "")
        if search:
            memories = memory_store.search_memories(search)
        else:
            memories = memory_store.get_all_memories()
        return json_response({"memories": memories})

    if path == "/api/memory" and method == "POST":
        body = json.loads(read_request_body(handler))
        action = body.get("action", "remember")
        if action == "remember":
            memory_store.remember(
                body.get("key", ""),
                body.get("value", ""),
                body.get("category", "general")
            )
            return json_response({"status": "remembered"})
        elif action == "forget":
            success = memory_store.forget(body.get("key", ""), body.get("category", "general"))
            return json_response({"status": "forgotten" if success else "not_found"})
        elif action == "update_profile":
            memory_store.update_user_profile(body.get("data", {}))
            return json_response({"status": "updated"})
        return json_response({"error": "Unknown action"}, 400)

    if path == "/api/memory/profile" and method == "GET":
        return json_response({"profile": memory_store.get_user_profile()})

    if path == "/api/memory/notes" and method == "GET":
        notes = memory_store.get_agent_notes()
        return json_response({"notes": notes})

    # Skills
    if path == "/api/skills" and method == "GET":
        search = query.get("q", "")
        skills = skill_manager.list_skills(search)
        return json_response({"skills": skills})

    if path == "/api/skills" and method == "POST":
        body = json.loads(read_request_body(handler))
        skill = skill_manager.learn_skill(
            name=body.get("name", "Unnamed"),
            description=body.get("description", ""),
            content=body.get("content", ""),
            tags=body.get("tags", [])
        )
        return json_response({"skill": skill})

    if path.startswith("/api/skills/") and method == "GET":
        skill_id = path.split("/")[-1]
        skill = skill_manager.get_skill(skill_id)
        if skill:
            return json_response({"skill": skill})
        return json_response({"error": "Skill not found"}, 404)

    if path.startswith("/api/skills/") and method == "DELETE":
        skill_id = path.split("/")[-1]
        if skill_manager.delete_skill(skill_id):
            return json_response({"status": "deleted"})
        return json_response({"error": "Skill not found"}, 404)

    # Tools
    if path == "/api/tools" and method == "GET":
        tools = [
            {"name": "read_file", "description": "Read file contents", "category": "files"},
            {"name": "write_file", "description": "Write to a file", "category": "files"},
            {"name": "list_files", "description": "List directory contents", "category": "files"},
            {"name": "search_files", "description": "Search for content in files", "category": "files"},
            {"name": "run_command", "description": "Execute shell commands", "category": "system"},
            {"name": "web_search", "description": "Search the web", "category": "web"},
            {"name": "memory_recall", "description": "Recall from memory", "category": "memory"},
            {"name": "memory_remember", "description": "Store to memory", "category": "memory"},
            {"name": "skill_list", "description": "List available skills", "category": "skills"},
            {"name": "skill_use", "description": "Use a specific skill", "category": "skills"},
            {"name": "task_create", "description": "Create a sub-task", "category": "tasks"},
            {"name": "task_status", "description": "Check task status", "category": "tasks"},
        ]
        return json_response({"tools": tools})

    if path == "/api/tools/execute" and method == "POST":
        body = json.loads(read_request_body(handler))
        result = main_agent.execute_tool(body.get("tool", ""), body.get("params", {}))
        return json_response({"result": result.to_dict()})

    # Workspace
    if path == "/api/workspace" and method == "GET":
        workspace_path = query.get("path", str(WORKSPACE_DIR))
        result = main_agent.execute_tool("list_files", {"path": workspace_path})
        return json_response({"files": result})

    if path == "/api/workspace/read" and method == "POST":
        body = json.loads(read_request_body(handler))
        result = main_agent.execute_tool("read_file", {"path": body.get("path", "")})
        return json_response({"content": result})

    if path == "/api/workspace/write" and method == "POST":
        body = json.loads(read_request_body(handler))
        result = main_agent.execute_tool("write_file", {
            "path": body.get("path", ""),
            "content": body.get("content", "")
        })
        return json_response({"result": result})

    # 404
    return json_response({"error": "Not found", "path": path}, 404)


def handle_index(handler: BaseHTTPRequestHandler) -> Tuple[bytes, int, Dict[str, str]]:
    """Serve the main index.html."""
    index_path = os.path.join(os.path.dirname(os.path.dirname(__file__)), "static", "index.html")
    if os.path.exists(index_path):
        return file_response(index_path, "text/html; charset=utf-8")
    return html_response("<h1>NexusMind</h1><p>Static files not found. Run from project root.</p>", 200)


def handle_static(path: str) -> Tuple[bytes, int, Dict[str, str]]:
    """Serve static files."""
    static_dir = os.path.join(os.path.dirname(os.path.dirname(__file__)), "static")
    # path is like /static/style.css, we want just style.css
    relative_path = path[len("/static/"):] if path.startswith("/static/") else path.lstrip("/")
    file_path = os.path.join(static_dir, relative_path)

    # Prevent directory traversal
    if not os.path.abspath(file_path).startswith(os.path.abspath(static_dir)):
        return json_response({"error": "Forbidden"}, 403)

    if not os.path.exists(file_path):
        return json_response({"error": "Not found"}, 404)

    content_types = {
        ".html": "text/html; charset=utf-8",
        ".css": "text/css; charset=utf-8",
        ".js": "application/javascript; charset=utf-8",
        ".json": "application/json; charset=utf-8",
        ".png": "image/png",
        ".jpg": "image/jpeg",
        ".svg": "image/svg+xml",
        ".ico": "image/x-icon",
        ".woff": "font/woff",
        ".woff2": "font/woff2",
    }
    ext = os.path.splitext(file_path)[1].lower()
    content_type = content_types.get(ext, "application/octet-stream")

    return file_response(file_path, content_type)


def handle_sse(handler: BaseHTTPRequestHandler, stream_id: str) -> Tuple[bytes, int, Dict[str, str]]:
    """Handle SSE streaming endpoint."""
    stream = stream_manager.get_stream(stream_id)
    if not stream:
        return json_response({"error": "Stream not found"}, 404)

    # SSE headers
    handler.send_response(200)
    handler.send_header("Content-Type", "text/event-stream; charset=utf-8")
    handler.send_header("Cache-Control", "no-cache")
    handler.send_header("Connection", "keep-alive")
    handler.send_header("X-Accel-Buffering", "no")
    handler.send_header("Access-Control-Allow-Origin", "*")
    handler.end_headers()

    # Stream events
    while stream.is_active:
        event = stream.get_event(timeout=30.0)
        if event:
            try:
                handler.wfile.write(event.encode('utf-8'))
                handler.wfile.flush()
            except (BrokenPipeError, ConnectionResetError):
                break

    return (b"", 200, {})
