from decimal import Decimal

from src.fintech_routing import PaymentEvent, choose_provider, process_payment, verify_notification


def test_excluding_incumbent_moves_a_low_risk_payment_to_backup() -> None:
    event = PaymentEvent("evt-1", Decimal("125.00"), "payment.events", 12)
    assert choose_provider(event, "incumbent-payments").provider == "backup-payments"


def test_high_risk_payment_is_reviewed_before_provider_selection() -> None:
    event = PaymentEvent("evt-2", Decimal("9000.00"), "payment.events", 88)
    audit = process_payment(event, "incumbent-payments")
    assert audit.provider == "manual-review"
    assert audit.action == "review"


def test_notification_signature_is_checked() -> None:
    body = b'{"event_id":"evt-1"}'
    import hashlib
    import hmac
    signature = hmac.new(b"audit-secret", body, hashlib.sha256).hexdigest()
    assert verify_notification(body, signature, "audit-secret")

