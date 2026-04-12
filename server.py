#!/usr/bin/env python3
"""
NexusMind Server - AI Agent Orchestration Platform
A zero-framework, zero-build web server combining beautiful UI with powerful AI agent capabilities.

Usage:
    python server.py              # Start the server
    python server.py --port 8080  # Custom port
    python server.py --host 0.0.0.0  # Bind to all interfaces
"""

import sys
import os
import argparse
from http.server import ThreadingHTTPServer, BaseHTTPRequestHandler
from typing import Tuple

# Add project root to path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from api.config import config, DATA_DIR, SKILLS_DIR
from api.skills import install_builtin_skills
from api.routes import handle_route


class NexusMindHandler(BaseHTTPRequestHandler):
    """HTTP request handler for NexusMind."""

    protocol_version = "HTTP/1.1"

    def do_GET(self):
        self._handle_request("GET")

    def do_POST(self):
        self._handle_request("POST")

    def do_PUT(self):
        self._handle_request("PUT")

    def do_DELETE(self):
        self._handle_request("DELETE")

    def do_OPTIONS(self):
        self._handle_request("OPTIONS")

    def _handle_request(self, method: str):
        try:
            body, status, headers = handle_route(self, method, self.path)
            self.send_response(status)
            for key, value in headers.items():
                self.send_header(key, value)
            self.end_headers()
            if body:
                self.wfile.write(body)
        except ConnectionResetError:
            pass
        except Exception as e:
            try:
                error_body = f'{{"error": "{str(e)}"}}'.encode('utf-8')
                self.send_response(500)
                self.send_header("Content-Type", "application/json")
                self.send_header("Content-Length", str(len(error_body)))
                self.end_headers()
                self.wfile.write(error_body)
            except Exception:
                pass

    def log_message(self, format, *args):
        """Custom logging format."""
        timestamp = self.log_date_time_string()
        method = args[1] if len(args) > 1 else "?"
        path = args[2] if len(args) > 2 else "?"
        status = args[0] if args else "?"
        print(f"  {timestamp} | {method} {path} -> {status}")


def main():
    parser = argparse.ArgumentParser(description="NexusMind - AI Agent Orchestration Platform")
    parser.add_argument("--host", default=None, help="Server host (default: from config)")
    parser.add_argument("--port", type=int, default=None, help="Server port (default: from config)")
    parser.add_argument("--debug", action="store_true", help="Enable debug mode")
    args = parser.parse_args()

    host = args.host or config.server_host
    port = args.port or config.server_port

    # Initialize built-in skills
    install_builtin_skills()

    # Create server
    server = ThreadingHTTPServer((host, port), NexusMindHandler)

    # Print banner
    print()
    print("  ╔══════════════════════════════════════════════════╗")
    print("  ║                                                  ║")
    print("  ║     🧠 NexusMind v1.0.0                         ║")
    print("  ║     AI Agent Orchestration Platform              ║")
    print("  ║                                                  ║")
    print("  ╚══════════════════════════════════════════════════╝")
    print()
    print(f"  🌐 Server running at: http://{host}:{port}")
    print(f"  📁 Data directory:    {DATA_DIR}")
    print(f"  📚 Skills installed:  {len(list(SKILLS_DIR.glob('*/SKILL.json')))}")
    print(f"  🔑 Provider:          {config.default_provider}")
    print(f"  🤖 Model:             {config.default_model}")
    print()
    print("  Press Ctrl+C to stop the server.")
    print()

    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\n  👋 NexusMind server stopped.")
        server.server_close()


if __name__ == "__main__":
    main()
