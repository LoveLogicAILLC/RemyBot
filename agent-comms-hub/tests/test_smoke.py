from agent_comms_hub.config import AppConfig
from agent_comms_hub.dispatcher import MessageDispatcher


def test_financial_simulation_and_hash_chain(tmp_path):
    cfg = AppConfig.load("config.example.json")
    cfg = AppConfig(
        acp_peers=cfg.acp_peers,
        a2a_peers=cfg.a2a_peers,
        mcp_servers=cfg.mcp_servers,
        ap2_merchants=cfg.ap2_merchants,
        x402_services=cfg.x402_services,
        mattermost=cfg.mattermost,
        history_file=str(tmp_path / "history.jsonl"),
        financial_policy=cfg.financial_policy,
    )
    d = MessageDispatcher(cfg)
    resp = d.dispatch_ap2("demo-merchant", 5, "USD", "unit test", approved=True)
    assert resp["ok"] is True
    assert d.verify_history() is True
