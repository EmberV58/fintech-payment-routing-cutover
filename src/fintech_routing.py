from __future__ import annotations

import hashlib
import hmac
import json
import os
import time
from dataclasses import dataclass
from decimal import Decimal
from typing import Any, Callable, Mapping
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen

ROUTING_CAPABILITY = "account.routing.set"


class InfraiError(Exception):
    def __init__(self, code: str, detail: Any, status: int) -> None:
        super().__init__(str(detail))
        self.code = code
        self.detail = detail
        self.status = status


class InfraiClient:
    def __init__(self, api_key: str | None = None, opener: Callable[..., Any] = urlopen) -> None:
        self.api_key = api_key or os.environ["INFRAI_API_KEY"]
        self.opener = opener
        self.base_url = "https://api.infrai.cc"

    def request(self, method: str, path: str, body: Mapping[str, Any] | None = None) -> dict[str, Any]:
        payload = None if body is None else json.dumps(body).encode("utf-8")
        headers = {"Authorization": f"Bearer {self.api_key}", "Content-Type": "application/json"}
        for attempt in range(4):
            request = Request(self.base_url + path, data=payload, headers=headers, method=method)
            try:
                response = self.opener(request, timeout=10)
                status = response.status
                raw = response.read()
            except HTTPError as error:
                status = error.code
                raw = error.read()
                if status >= 500 or status == 429:
                    if status == 429 and attempt < 3:
                        retry_after = error.headers.get("Retry-After")
                        delay = float(retry_after) if retry_after else 2**attempt
                        time.sleep(delay)
                        continue
                    raise InfraiError("HTTP_ERROR", raw.decode("utf-8", "replace"), status)
            except URLError as error:
                raise InfraiError("TRANSPORT_ERROR", str(error), 0) from error
            envelope = json.loads(raw.decode("utf-8"))
            if not envelope.get("ok"):
                detail = envelope.get("error", {})
                raise InfraiError(str(detail.get("code", "REQUEST_REJECTED")), detail, status)
            return envelope
        raise InfraiError("RATE_LIMITED", "request retry budget exhausted", 429)


@dataclass(frozen=True)
class PaymentEvent:
    event_id: str
    amount_usd: Decimal
    capability: str
    risk_score: int


@dataclass(frozen=True)
class RoutingDecision:
    provider: str
    reason: str


@dataclass(frozen=True)
class AuditNotification:
    event_id: str
    provider: str
    action: str


def choose_provider(event: PaymentEvent, excluded_provider: str | None) -> RoutingDecision:
    if event.risk_score >= 70:
        return RoutingDecision("manual-review", "risk score requires review")
    if excluded_provider == "incumbent-payments":
        return RoutingDecision("backup-payments", "incumbent excluded for this capability")
    return RoutingDecision("incumbent-payments", "existing provider remains selected")


def apply_routing(client: InfraiClient, capability: str, excluded_provider: str | None) -> dict[str, Any]:
    body: dict[str, Any] = {"capability": capability}
    if excluded_provider is not None:
        body["exclude"] = [excluded_provider]
    return client.request("PUT", "/v1/account/routing/set", body)


def read_routing(client: InfraiClient) -> dict[str, Any]:
    return client.request("GET", "/v1/account/routing/get")


def verify_notification(raw_body: bytes, signature: str, secret: str) -> bool:
    expected = hmac.new(secret.encode(), raw_body, hashlib.sha256).hexdigest()
    return hmac.compare_digest(expected, signature)


def process_payment(event: PaymentEvent, excluded_provider: str | None) -> AuditNotification:
    decision = choose_provider(event, excluded_provider)
    return AuditNotification(event.event_id, decision.provider, "review" if event.risk_score >= 70 else "authorize")


def run_cutover(client: InfraiClient) -> dict[str, Any]:
    """Apply the migration preference and return the server envelope for logging."""
    apply_routing(client, ROUTING_CAPABILITY, "incumbent-payments")
    return read_routing(client)
