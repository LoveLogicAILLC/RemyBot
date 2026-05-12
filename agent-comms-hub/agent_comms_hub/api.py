from __future__ import annotations

import json
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from typing import Any

from .config import AppConfig
from .dispatcher import MessageDispatcher


def json_response(handler: BaseHTTPRequestHandler, status: int, payload: Any) -> None:
    body = json.dumps(payload, sort_keys=True).encode("utf-8")
    handler.send_response(status)
    handler.send_header("Content-Type", "application/json")
    handler.send_header("Content-Length", str(len(body)))
    handler.end_headers()
    handler.wfile.write(body)


class HubAPI(BaseHTTPRequestHandler):
    dispatcher: MessageDispatcher

    def _body(self) -> dict[str, Any]:
        length = int(self.headers.get("Content-Length", "0"))
        if not length:
            return {}
        return json.loads(self.rfile.read(length).decode("utf-8"))

    def do_GET(self) -> None:
        if self.path == "/api/peers":
            json_response(self, 200, self.dispatcher.peers())
        elif self.path == "/api/history":
            json_response(self, 200, self.dispatcher.all_history())
        elif self.path == "/api/history/verify":
            json_response(self, 200, {"ok": self.dispatcher.verify_history()})
        else:
            json_response(self, 404, {"ok": False, "error": "not found"})

    def do_POST(self) -> None:
        try:
            data = self._body()
            protocol = str(data.get("protocol", "acp")).lower()
            if protocol == "acp":
                resp = self.dispatcher.dispatch_acp(str(data["message"]), data.get("peer"), bool(data.get("mattermost", False)))
            elif protocol == "a2a":
                resp = self.dispatcher.dispatch_a2a(str(data["peer"]), str(data.get("task_name", "task")), str(data["message"]))
            elif protocol == "mcp":
                resp = self.dispatcher.dispatch_mcp(str(data["server"]), str(data["tool"]), dict(data.get("params", {})))
            elif protocol == "ap2":
                resp = self.dispatcher.dispatch_ap2(str(data["merchant"]), float(data["amount"]), str(data.get("currency", "USD")), str(data.get("description", "")), str(data.get("mandate_type", "cart")), bool(data.get("approved", False)), str(data.get("approver", "human")))
            elif protocol == "x402":
                resp = self.dispatcher.dispatch_x402(str(data["service"]), float(data["amount"]), str(data.get("currency", "USDC")), str(data.get("description", "")), bool(data.get("approved", False)), str(data.get("approver", "human")))
            else:
                json_response(self, 400, {"ok": False, "error": f"unsupported protocol: {protocol}"})
                return
            json_response(self, 200, resp)
        except Exception as e:
            json_response(self, 400, {"ok": False, "error": str(e)})


def run_api(host: str = "127.0.0.1", port: int = 8000, config: AppConfig | None = None) -> None:
    HubAPI.dispatcher = MessageDispatcher(config or AppConfig.load())
    ThreadingHTTPServer((host, port), HubAPI).serve_forever()
