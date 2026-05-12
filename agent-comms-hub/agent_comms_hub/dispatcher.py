from __future__ import annotations

from dataclasses import asdict
from typing import Any

from .clients import A2AClient, ACPClient, MCPClient, MattermostClient
from .config import AppConfig
from .finance import AP2Client, Approval, PaymentIntent, X402Client
from .history import MessageHistory


class MessageDispatcher:
    def __init__(self, config: AppConfig) -> None:
        self.config = config
        self.history = MessageHistory(config.history_file)
        self.acp = {p.name: ACPClient(p.url) for p in config.acp_peers}
        self.a2a = {p.name: A2AClient(p.url) for p in config.a2a_peers}
        self.mcp = {p.name: MCPClient(p.url) for p in config.mcp_servers}
        self.ap2 = {p.name: AP2Client(p.url, config.financial_policy) for p in config.ap2_merchants}
        self.x402 = {p.name: X402Client(p.url, config.financial_policy) for p in config.x402_services}
        self.mattermost = MattermostClient(config.mattermost.base_url, config.mattermost.token, config.mattermost.channel_id) if config.mattermost else None

    def dispatch_acp(self, message: str, peer: str | None = None, mirror: bool = False) -> dict[str, Any]:
        targets = {peer: self.acp[peer]} if peer else self.acp
        result: dict[str, Any] = {"protocol": "acp", "results": {}, "mattermost": None}
        for name, client in targets.items():
            resp = client.send(name, message)
            result["results"][name] = resp
            self.history.append("acp", name, {"message": message}, resp, risk="low")
        if mirror and self.mattermost:
            mm_resp = self.mattermost.post(message)
            result["mattermost"] = mm_resp
            self.history.append("mattermost", "channel", {"message": message}, mm_resp, risk="medium")
        return result

    def dispatch_a2a(self, peer: str, task_name: str, message: str) -> dict[str, Any]:
        if peer not in self.a2a:
            return {"ok": False, "error": f"unknown A2A peer: {peer}"}
        resp = self.a2a[peer].submit_task(task_name, message)
        self.history.append("a2a", peer, {"task_name": task_name, "message": message}, resp, risk="medium")
        return resp

    def dispatch_mcp(self, server: str, tool: str, params: dict[str, Any]) -> dict[str, Any]:
        if server not in self.mcp:
            return {"ok": False, "error": f"unknown MCP server: {server}"}
        resp = self.mcp[server].call_tool(tool, params)
        self.history.append("mcp", server, {"tool": tool, "params": params}, resp, risk="medium")
        return resp

    def dispatch_ap2(self, merchant: str, amount: float, currency: str, description: str, mandate_type: str = "cart", approved: bool = False, approver: str = "human") -> dict[str, Any]:
        if merchant not in self.ap2:
            return {"ok": False, "error": f"unknown AP2 merchant: {merchant}"}
        intent = PaymentIntent(merchant, amount, currency, description, mandate_type)
        approval = Approval.yes(approver) if approved else None
        resp = self.ap2[merchant].create_mandate(intent, approval)
        self.history.append(
            "ap2",
            merchant,
            asdict(intent),
            resp,
            risk="high",
            value={"amount": amount, "currency": currency.upper(), "movement": False, "simulation_only": self.config.financial_policy.simulation_only},
            approval=resp.get("approval", {}),
        )
        return resp

    def dispatch_x402(self, service: str, amount: float, currency: str, description: str, approved: bool = False, approver: str = "human") -> dict[str, Any]:
        if service not in self.x402:
            return {"ok": False, "error": f"unknown x402 service: {service}"}
        intent = PaymentIntent(service, amount, currency, description, "payment_required")
        approval = Approval.yes(approver) if approved else None
        resp = self.x402[service].pay_and_request(intent, approval)
        self.history.append(
            "x402",
            service,
            asdict(intent),
            resp,
            risk="high",
            value={"amount": amount, "currency": currency.upper(), "movement": False, "simulation_only": self.config.financial_policy.simulation_only},
            approval=resp.get("approval", {}),
        )
        return resp

    def peers(self) -> dict[str, Any]:
        return {
            "acp": list(self.acp),
            "a2a": list(self.a2a),
            "mcp": list(self.mcp),
            "ap2": list(self.ap2),
            "x402": list(self.x402),
            "mattermost": bool(self.mattermost),
        }

    def all_history(self) -> list[dict[str, Any]]:
        return self.history.all()

    def verify_history(self) -> bool:
        return self.history.verify_chain()
