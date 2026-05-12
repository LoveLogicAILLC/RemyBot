from __future__ import annotations

from typing import Any

from .http_json import request_json


class ACPClient:
    def __init__(self, base_url: str) -> None:
        self.base_url = base_url.rstrip("/")

    def send(self, agent: str, message: str) -> dict[str, Any]:
        return request_json("POST", f"{self.base_url}/agents/{agent}/runs", {"input": [{"content": message}]})


class A2AClient:
    def __init__(self, base_url: str) -> None:
        self.base_url = base_url.rstrip("/")

    def agent_card(self) -> dict[str, Any]:
        return request_json("GET", f"{self.base_url}/.well-known/agent.json")

    def submit_task(self, task_name: str, message: str) -> dict[str, Any]:
        return request_json("POST", f"{self.base_url}/tasks", {"task": {"name": task_name, "input": [{"type": "text", "content": message}]}})


class MCPClient:
    def __init__(self, base_url: str) -> None:
        self.base_url = base_url.rstrip("/")

    def call_tool(self, tool: str, params: dict[str, Any]) -> dict[str, Any]:
        return request_json("POST", f"{self.base_url}/tools/{tool}/invoke", {"input": params})


class MattermostClient:
    def __init__(self, base_url: str, token: str, channel_id: str) -> None:
        self.base_url = base_url.rstrip("/")
        self.token = token
        self.channel_id = channel_id

    def post(self, message: str) -> dict[str, Any]:
        return request_json(
            "POST",
            f"{self.base_url}/api/v4/posts",
            {"channel_id": self.channel_id, "message": message},
            headers={"Authorization": f"Bearer {self.token}"},
        )
