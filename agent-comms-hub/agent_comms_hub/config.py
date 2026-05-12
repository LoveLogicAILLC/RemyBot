from __future__ import annotations

import json
import os
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any


@dataclass(frozen=True)
class Endpoint:
    name: str
    url: str

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> "Endpoint":
        name = data.get("name")
        url = data.get("url")
        if not isinstance(name, str) or not name.strip():
            raise ValueError("endpoint.name must be a non-empty string")
        if not isinstance(url, str) or not url.strip():
            raise ValueError(f"endpoint.url for {name!r} must be a non-empty string")
        return cls(name=name.strip(), url=url.rstrip("/"))


@dataclass(frozen=True)
class MattermostConfig:
    base_url: str
    token: str
    channel_id: str

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> "MattermostConfig":
        base_url = data.get("base_url")
        token = data.get("token")
        channel_id = data.get("channel_id")
        if not all(isinstance(v, str) and v.strip() for v in (base_url, token, channel_id)):
            raise ValueError("mattermost requires base_url, token, and channel_id")
        return cls(base_url=base_url.rstrip("/"), token=token, channel_id=channel_id)


@dataclass(frozen=True)
class FinancialPolicy:
    simulation_only: bool = True
    require_human_approval: bool = True
    max_amount: float = 0.0
    allowed_currencies: list[str] = field(default_factory=lambda: ["USD", "USDC"])
    allowed_merchants: list[str] = field(default_factory=list)

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> "FinancialPolicy":
        return cls(
            simulation_only=bool(data.get("simulation_only", True)),
            require_human_approval=bool(data.get("require_human_approval", True)),
            max_amount=float(data.get("max_amount", 0.0)),
            allowed_currencies=[str(x).upper() for x in data.get("allowed_currencies", ["USD", "USDC"])],
            allowed_merchants=[str(x) for x in data.get("allowed_merchants", [])],
        )


@dataclass(frozen=True)
class AppConfig:
    acp_peers: list[Endpoint] = field(default_factory=list)
    a2a_peers: list[Endpoint] = field(default_factory=list)
    mcp_servers: list[Endpoint] = field(default_factory=list)
    ap2_merchants: list[Endpoint] = field(default_factory=list)
    x402_services: list[Endpoint] = field(default_factory=list)
    mattermost: MattermostConfig | None = None
    history_file: str = "./agent_comms_history.jsonl"
    financial_policy: FinancialPolicy = field(default_factory=FinancialPolicy)

    @classmethod
    def load(cls, path: str | None = None) -> "AppConfig":
        config_path = Path(path or os.getenv("CONFIG_FILE", "config.json"))
        raw: dict[str, Any] = {}
        if config_path.exists():
            with config_path.open("r", encoding="utf-8") as f:
                raw = json.load(f)

        def endpoints(key: str, env_key: str) -> list[Endpoint]:
            data = raw.get(key)
            if data is None and os.getenv(env_key):
                data = json.loads(os.environ[env_key])
            if data is None:
                return []
            if not isinstance(data, list):
                raise ValueError(f"{key} must be a list")
            return [Endpoint.from_dict(item) for item in data]

        mm = None
        mm_raw = raw.get("mattermost")
        if mm_raw:
            if not isinstance(mm_raw, dict):
                raise ValueError("mattermost must be an object")
            mm = MattermostConfig.from_dict(mm_raw)
        elif os.getenv("MATTERMOST_BASE_URL") and os.getenv("MATTERMOST_TOKEN") and os.getenv("MATTERMOST_CHANNEL_ID"):
            mm = MattermostConfig(
                base_url=os.environ["MATTERMOST_BASE_URL"].rstrip("/"),
                token=os.environ["MATTERMOST_TOKEN"],
                channel_id=os.environ["MATTERMOST_CHANNEL_ID"],
            )

        policy_raw = raw.get("financial_policy", {})
        if not isinstance(policy_raw, dict):
            raise ValueError("financial_policy must be an object")

        return cls(
            acp_peers=endpoints("acp_peers", "ACP_PEERS"),
            a2a_peers=endpoints("a2a_peers", "A2A_PEERS"),
            mcp_servers=endpoints("mcp_servers", "MCP_SERVERS"),
            ap2_merchants=endpoints("ap2_merchants", "AP2_MERCHANTS"),
            x402_services=endpoints("x402_services", "X402_SERVICES"),
            mattermost=mm,
            history_file=str(raw.get("history_file") or os.getenv("HISTORY_FILE") or "./agent_comms_history.jsonl"),
            financial_policy=FinancialPolicy.from_dict(policy_raw),
        )
