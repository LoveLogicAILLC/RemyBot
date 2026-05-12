from __future__ import annotations

import argparse
import json

from .api import run_api
from .config import AppConfig
from .dispatcher import MessageDispatcher
from .tui import run_tui


def load_config(path: str | None) -> AppConfig:
    return AppConfig.load(path)


def send_cmd(args: argparse.Namespace) -> None:
    d = MessageDispatcher(load_config(args.config))
    protocol = args.protocol
    if protocol == "acp":
        resp = d.dispatch_acp(args.message, args.peer, args.mattermost)
    elif protocol == "a2a":
        resp = d.dispatch_a2a(args.peer, args.task_name or "task", args.message)
    elif protocol == "mcp":
        resp = d.dispatch_mcp(args.server, args.tool, json.loads(args.params or "{}"))
    elif protocol == "ap2":
        resp = d.dispatch_ap2(args.merchant, args.amount, args.currency, args.message, args.mandate_type, args.approve, args.approver)
    elif protocol == "x402":
        resp = d.dispatch_x402(args.service, args.amount, args.currency, args.message, args.approve, args.approver)
    else:
        raise SystemExit(f"unsupported protocol: {protocol}")
    print(json.dumps(resp, indent=2, sort_keys=True))


def peers_cmd(args: argparse.Namespace) -> None:
    print(json.dumps(MessageDispatcher(load_config(args.config)).peers(), indent=2))


def history_cmd(args: argparse.Namespace) -> None:
    d = MessageDispatcher(load_config(args.config))
    print(json.dumps({"ok": d.verify_history(), "records": d.all_history()}, indent=2, sort_keys=True))


def main() -> None:
    parser = argparse.ArgumentParser(prog="agent-comms-hub")
    parser.add_argument("--config", default=None)
    sub = parser.add_subparsers(dest="command", required=True)

    send = sub.add_parser("send")
    send.add_argument("--protocol", choices=["acp", "a2a", "mcp", "ap2", "x402"], default="acp")
    send.add_argument("--message", default="")
    send.add_argument("--peer")
    send.add_argument("--mattermost", action="store_true")
    send.add_argument("--task-name")
    send.add_argument("--server")
    send.add_argument("--tool")
    send.add_argument("--params")
    send.add_argument("--merchant")
    send.add_argument("--service")
    send.add_argument("--amount", type=float, default=0.0)
    send.add_argument("--currency", default="USDC")
    send.add_argument("--mandate-type", default="cart")
    send.add_argument("--approve", action="store_true")
    send.add_argument("--approver", default="human")
    send.set_defaults(func=send_cmd)

    api = sub.add_parser("api")
    api.add_argument("--host", default="127.0.0.1")
    api.add_argument("--port", type=int, default=8000)
    api.set_defaults(func=lambda a: run_api(a.host, a.port, load_config(a.config)))

    gui = sub.add_parser("gui")
    gui.set_defaults(func=lambda a: _run_gui(a))

    tui = sub.add_parser("tui")
    tui.set_defaults(func=lambda a: run_tui(load_config(a.config)))

    peers = sub.add_parser("peers")
    peers.set_defaults(func=peers_cmd)

    hist = sub.add_parser("history")
    hist.set_defaults(func=history_cmd)

    args = parser.parse_args()
    args.func(args)


def _run_gui(args: argparse.Namespace) -> None:
    from .gui_app import run_gui_app
    run_gui_app(load_config(args.config))


if __name__ == "__main__":
    main()
