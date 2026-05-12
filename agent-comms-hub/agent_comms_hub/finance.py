from __future__ import annotations

import hashlib
import json
import time
import uuid
from dataclasses import asdict, dataclass
from typing import Any

from .config import FinancialPolicy
from .http_json import request_json


@dataclass(frozen=True)
class Approval:
    approved: bool
    approver: str = "human"
    reason: str = ""
    ts: float = 0.0

    @classmethod
    def yes(cls, approver: str = "human", reason: str = "manual confirmation") -> "Approval":
        return cls(True, approver, reason, time.time())

    @classmethod
    def no(cls, reason: str) -> "Approval":
        return cls(False, "system", reason, time.time())


@dataclass(frozen=True)
class PaymentIntent:
    target: str
    amount: float
    currency: str
    description: str
    mandate_type: str = "cart"


def sign_simulated_mandate(intent: PaymentIntent) -> dict[str, Any]:
    payload = {
        "mandate_id": str(uuid.uuid4()),
        "target": intent.target,
        "amount": intent.amount,
        "currency": intent.currency.upper(),
        "description": intent.description,
        "mandate_type": intent.mandate_type,
        "issued_at": time.time(),
        "mode": "SIMULATED_SIGNATURE_ONLY",
    }
    payload["signature"] = hashlib.sha256(json.dumps(payload, sort_keys=True).encode("utf-8")).hexdigest()
    return payload


class FinancialGuard:
    def __init__(self, policy: FinancialPolicy) -> None:
        self.policy = policy

    def evaluate(self, intent: PaymentIntent, approval: Approval | None = None) -> Approval:
        if intent.amount <= 0:
            return Approval.no("amount must be positive")
        if self.policy.max_amount and intent.amount > self.policy.max_amount:
            return Approval.no(f"amount exceeds max_amount={self.policy.max_amount}")
        if intent.currency.upper() not in self.policy.allowed_currencies:
            return Approval.no(f"currency {intent.currency} is not allowed")
        if self.policy.allowed_merchants and intent.target not in self.policy.allowed_merchants:
            return Approval.no(f"target {intent.target} is not in allowed_merchants")
        if self.policy.require_human_approval and not (approval and approval.approved):
            return Approval.no("human approval required")
        return approval or Approval.yes("policy", "policy permitted")


class AP2Client:
    def __init__(self, merchant_url: str, policy: FinancialPolicy) -> None:
        self.merchant_url = merchant_url.rstrip("/")
        self.guard = FinancialGuard(policy)
        self.policy = policy

    def create_mandate(self, intent: PaymentIntent, approval: Approval | None = None) -> dict[str, Any]:
        decision = self.guard.evaluate(intent, approval)
        mandate = sign_simulated_mandate(intent)
        result = {"ok": decision.approved, "approval": asdict(decision), "mandate": mandate, "simulation_only": self.policy.simulation_only}
        if not decision.approved or self.policy.simulation_only:
            return result
        return request_json("POST", f"{self.merchant_url}/ap2/mandates", mandate)


class X402Client:
    def __init__(self, service_url: str, policy: FinancialPolicy) -> None:
        self.service_url = service_url.rstrip("/")
        self.guard = FinancialGuard(policy)
        self.policy = policy

    def pay_and_request(self, intent: PaymentIntent, approval: Approval | None = None) -> dict[str, Any]:
        decision = self.guard.evaluate(intent, approval)
        payment_proof = sign_simulated_mandate(intent)
        if not decision.approved:
            return {"ok": False, "approval": asdict(decision), "payment_proof": payment_proof, "simulation_only": self.policy.simulation_only}
        if self.policy.simulation_only:
            return {
                "ok": True,
                "approval": asdict(decision),
                "payment_proof": payment_proof,
                "simulation_only": True,
                "flow": ["request", "402_payment_required", "simulated_payment_proof", "retry_skipped"],
            }
        return request_json("GET", self.service_url, headers={"X-PAYMENT": json.dumps(payment_proof)})
