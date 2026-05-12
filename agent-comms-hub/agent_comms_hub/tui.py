from __future__ import annotations

import json
from typing import Any

from .config import AppConfig
from .dispatcher import MessageDispatcher


def _choose(label: str, items: list[str]) -> str | None:
    if not items:
        print(f"No {label} configured.")
        return None
    for i, item in enumerate(items, 1):
        print(f"{i}. {item}")
    try:
        idx = int(input(f"Choose {label}: "))
        return items[idx - 1]
    except Exception:
        print("Invalid choice.")
        return None


def run_tui(config: AppConfig | None = None) -> None:
    d = MessageDispatcher(config or AppConfig.load())
    while True:
        print("\nAgent Comms Hub")
        print("1. ACP message")
        print("2. A2A task")
        print("3. MCP tool")
        print("4. AP2 mandate simulation")
        print("5. x402 payment simulation")
        print("6. Show peers")
        print("7. Show history")
        print("8. Verify history hash chain")
        print("0. Quit")
        choice = input("> ").strip()
        try:
            if choice == "0":
                return
            if choice == "1":
                peer = _choose("ACP peer", ["*"] + list(d.acp))
                msg = input("Message: ")
                print(json.dumps(d.dispatch_acp(msg, None if peer == "*" else peer), indent=2))
            elif choice == "2":
                peer = _choose("A2A peer", list(d.a2a))
                if peer:
                    print(json.dumps(d.dispatch_a2a(peer, input("Task name: ") or "task", input("Message: ")), indent=2))
            elif choice == "3":
                server = _choose("MCP server", list(d.mcp))
                if server:
                    tool = input("Tool: ")
                    params_raw = input("Params JSON {}: ") or "{}"
                    print(json.dumps(d.dispatch_mcp(server, tool, json.loads(params_raw)), indent=2))
            elif choice == "4":
                merchant = _choose("AP2 merchant", list(d.ap2))
                if merchant:
                    print(json.dumps(d.dispatch_ap2(merchant, float(input("Amount: ")), input("Currency [USD]: ") or "USD", input("Description: "), approved=input("Approve? y/N: ").lower().startswith("y")), indent=2))
            elif choice == "5":
                service = _choose("x402 service", list(d.x402))
                if service:
                    print(json.dumps(d.dispatch_x402(service, float(input("Amount: ")), input("Currency [USDC]: ") or "USDC", input("Description: "), approved=input("Approve? y/N: ").lower().startswith("y")), indent=2))
            elif choice == "6":
                print(json.dumps(d.peers(), indent=2))
            elif choice == "7":
                print(json.dumps(d.all_history(), indent=2))
            elif choice == "8":
                print({"ok": d.verify_history()})
        except KeyboardInterrupt:
            return
        except Exception as e:
            print({"ok": False, "error": str(e)})
