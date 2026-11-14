import json

from .fintech_routing import InfraiClient, PaymentEvent, process_payment, run_cutover


def main() -> None:
    event = PaymentEvent("payment-evt-1001", 2400, "payment.events", 18)
    result = process_payment(event, "incumbent-payments")
    print(json.dumps({"audit": result.__dict__}, sort_keys=True))
    if __name__ == "__main__":
        print(json.dumps(run_cutover(InfraiClient()), sort_keys=True))


if __name__ == "__main__":
    main()
