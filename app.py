# app.py

import hashlib
import json
from http.server import BaseHTTPRequestHandler, HTTPServer


EMAIL = "22f3001028@ds.study.iitm.ac.in"


class MCPHandler(BaseHTTPRequestHandler):

    def send_json(self, data, status=200):
        body = json.dumps(data).encode("utf-8")

        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()

        self.wfile.write(body)

    def do_POST(self):

        content_length = int(
            self.headers.get("Content-Length", 0)
        )

        body = self.rfile.read(content_length)

        try:
            request = json.loads(body)
        except Exception:
            self.send_json(
                {
                    "jsonrpc": "2.0",
                    "id": None,
                    "error": {
                        "code": -32700,
                        "message": "Invalid JSON"
                    }
                },
                400
            )
            return

        method = request.get("method")
        request_id = request.get("id")

        # MCP initialize
        if method == "initialize":

            self.send_json({
                "jsonrpc": "2.0",
                "id": request_id,
                "result": {
                    "protocolVersion": "2025-03-26",
                    "capabilities": {
                        "tools": {}
                    },
                    "serverInfo": {
                        "name": "exam-mcp-server",
                        "version": "1.0.0"
                    }
                }
            })

        # MCP initialized notification
        elif method == "notifications/initialized":

            self.send_response(202)
            self.end_headers()

        # MCP tools/list
        elif method == "tools/list":

            self.send_json({
                "jsonrpc": "2.0",
                "id": request_id,
                "result": {
                    "tools": [
                        {
                            "name": "solve_challenge",
                            "description": "Solves the exam challenge using the HTTP request header.",
                            "inputSchema": {
                                "type": "object",
                                "properties": {},
                                "required": []
                            }
                        }
                    ]
                }
            })

        # MCP tools/call
        elif method == "tools/call":

            params = request.get("params", {})
            tool_name = params.get("name")

            if tool_name != "solve_challenge":

                self.send_json({
                    "jsonrpc": "2.0",
                    "id": request_id,
                    "error": {
                        "code": -32601,
                        "message": "Unknown tool"
                    }
                }, 404)

                return

            # Read challenge from HTTP header
            challenge = self.headers.get(
                "X-Exam-Challenge",
                ""
            )

            # Normalize registered email
            normalized_email = EMAIL.strip().lower()

            # Create:
            # SHA-256("${challenge}:${normalizedEmail}")
            value = (
                challenge
                + ":"
                + normalized_email
            )

            hash_value = hashlib.sha256(
                value.encode("utf-8")
            ).hexdigest()

            # First 16 lowercase hexadecimal characters
            answer = hash_value[:16]

            # Return exactly one MCP text content block
            self.send_json({
                "jsonrpc": "2.0",
                "id": request_id,
                "result": {
                    "content": [
                        {
                            "type": "text",
                            "text": answer
                        }
                    ]
                }
            })

        else:

            self.send_json({
                "jsonrpc": "2.0",
                "id": request_id,
                "error": {
                    "code": -32601,
                    "message": "Method not found"
                }
            }, 404)


if __name__ == "__main__":

    import os

    port = int(
        os.environ.get(
            "PORT",
            10000
        )
    )

    server = HTTPServer(
        ("0.0.0.0", port),
        MCPHandler
    )

    print(
        f"MCP server running on port {port}"
    )

    server.serve_forever()
