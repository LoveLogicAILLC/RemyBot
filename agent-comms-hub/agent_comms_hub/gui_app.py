from __future__ import annotations

import json
import threading
import tkinter as tk
from tkinter import messagebox, scrolledtext, ttk

from .config import AppConfig
from .dispatcher import MessageDispatcher


class HubGUI(tk.Tk):
    def __init__(self, dispatcher: MessageDispatcher) -> None:
        super().__init__()
        self.d = dispatcher
        self.title("Agent Communications Hub")
        self.geometry("860x620")
        self.protocol = tk.StringVar(value="acp")
        self.target = tk.StringVar(value="")
        self._build()
        self._refresh_targets()
        self._refresh_history()

    def _build(self) -> None:
        nb = ttk.Notebook(self)
        nb.pack(fill=tk.BOTH, expand=True)
        send = ttk.Frame(nb)
        hist = ttk.Frame(nb)
        nb.add(send, text="Send")
        nb.add(hist, text="History")

        row = ttk.Frame(send)
        row.pack(fill=tk.X, padx=10, pady=8)
        ttk.Label(row, text="Protocol").pack(side=tk.LEFT)
        proto = ttk.Combobox(row, textvariable=self.protocol, values=["acp", "a2a", "mcp", "ap2", "x402"], width=10, state="readonly")
        proto.pack(side=tk.LEFT, padx=6)
        proto.bind("<<ComboboxSelected>>", lambda _e: self._refresh_targets())
        ttk.Label(row, text="Target").pack(side=tk.LEFT)
        self.target_box = ttk.Combobox(row, textvariable=self.target, width=28, state="readonly")
        self.target_box.pack(side=tk.LEFT, padx=6)
        self.approve = tk.BooleanVar(value=False)
        ttk.Checkbutton(row, text="Approve high-risk financial action", variable=self.approve).pack(side=tk.LEFT, padx=12)

        fields = ttk.Frame(send)
        fields.pack(fill=tk.X, padx=10)
        self.task_or_tool = tk.StringVar(value="")
        self.amount = tk.StringVar(value="")
        self.currency = tk.StringVar(value="USDC")
        ttk.Label(fields, text="Task/Tool/Mandate").grid(row=0, column=0, sticky="w")
        ttk.Entry(fields, textvariable=self.task_or_tool, width=26).grid(row=0, column=1, padx=4)
        ttk.Label(fields, text="Amount").grid(row=0, column=2, sticky="w")
        ttk.Entry(fields, textvariable=self.amount, width=10).grid(row=0, column=3, padx=4)
        ttk.Label(fields, text="Currency").grid(row=0, column=4, sticky="w")
        ttk.Entry(fields, textvariable=self.currency, width=8).grid(row=0, column=5, padx=4)

        self.message = scrolledtext.ScrolledText(send, height=8)
        self.message.pack(fill=tk.X, padx=10, pady=8)
        ttk.Button(send, text="Dispatch", command=self._dispatch_thread).pack(pady=4)
        self.output = scrolledtext.ScrolledText(send, height=12, state=tk.DISABLED)
        self.output.pack(fill=tk.BOTH, expand=True, padx=10, pady=8)
        ttk.Button(hist, text="Refresh History", command=self._refresh_history).pack(pady=5)
        self.history = scrolledtext.ScrolledText(hist, state=tk.DISABLED)
        self.history.pack(fill=tk.BOTH, expand=True, padx=10, pady=8)

    def _refresh_targets(self) -> None:
        proto = self.protocol.get()
        peers = self.d.peers().get(proto, [])
        if proto == "acp":
            peers = ["*"] + peers
        self.target_box["values"] = peers
        self.target.set(peers[0] if peers else "")

    def _dispatch_thread(self) -> None:
        threading.Thread(target=self._dispatch, daemon=True).start()

    def _dispatch(self) -> None:
        try:
            proto = self.protocol.get()
            target = self.target.get()
            msg = self.message.get("1.0", tk.END).strip()
            if proto == "acp":
                resp = self.d.dispatch_acp(msg, None if target == "*" else target)
            elif proto == "a2a":
                resp = self.d.dispatch_a2a(target, self.task_or_tool.get() or "task", msg)
            elif proto == "mcp":
                params = json.loads(msg or "{}")
                resp = self.d.dispatch_mcp(target, self.task_or_tool.get(), params)
            elif proto == "ap2":
                resp = self.d.dispatch_ap2(target, float(self.amount.get()), self.currency.get(), msg, self.task_or_tool.get() or "cart", self.approve.get())
            elif proto == "x402":
                resp = self.d.dispatch_x402(target, float(self.amount.get()), self.currency.get(), msg, self.approve.get())
            else:
                resp = {"ok": False, "error": "unknown protocol"}
            self._append_output(json.dumps(resp, indent=2) + "\n")
            self._refresh_history()
        except Exception as e:
            messagebox.showerror("Dispatch error", str(e))

    def _append_output(self, text: str) -> None:
        self.output.configure(state=tk.NORMAL)
        self.output.insert(tk.END, text)
        self.output.see(tk.END)
        self.output.configure(state=tk.DISABLED)

    def _refresh_history(self) -> None:
        self.history.configure(state=tk.NORMAL)
        self.history.delete("1.0", tk.END)
        for rec in self.d.all_history():
            self.history.insert(tk.END, json.dumps(rec, sort_keys=True) + "\n")
        self.history.configure(state=tk.DISABLED)


def run_gui_app(config: AppConfig | None = None) -> None:
    app = HubGUI(MessageDispatcher(config or AppConfig.load()))
    app.mainloop()
