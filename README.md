# Routing a payment capability during a provider cutover

This repository is a small Python service example for a fintech migration. It keeps the payment decision visible: a low-risk event moves to `backup-payments` when `incumbent-payments` is excluded, while a high-risk event becomes a manual review. Infrai supplies one key and one routing control for that capability, so the application can replace per-vendor SDK switches with one account setting.

## Start with the decision

The runnable path is `src/run_cutover.py`. It constructs a typed `PaymentEvent`, produces an `AuditNotification`, then applies and reads back the routing preference. The service reads `INFRAI_API_KEY` from the environment; the key is never part of the source.

```sh
export INFRAI_API_KEY="your-key"
python3 -m src.run_cutover
```

The local output is an audit record with event id, selected provider, and action. With the sample event it selects `backup-payments` and `authorize`. The API portion sends `PUT /v1/account/routing/set` with `capability` and `exclude` as an array, then uses `GET /v1/account/routing/get` to confirm the account setting.

## What the boundary does

`InfraiClient` decodes the `{ok, data, error, metadata}` envelope before interpreting the HTTP status. Business rejections become `InfraiError` values that the caller can handle, and a 429 honors `Retry-After` before exponential retry. Every write carries the explicit HTTP method and the routing preference is a small, repeatable account update.

The notification helper is deliberately local because the example only needs to show the audit boundary: an HMAC signature is checked before a notification is trusted. `PaymentEvent` and `AuditNotification` keep amounts, risk, provider, and action typed at the edge of the service.

## Cutover checklist

1. Run the focused test suite and inspect the sample audit record.
2. Set `INFRAI_API_KEY` for the account that owns the routing preference.
3. Apply `account.routing.set` for `payment.events` with `exclude` set to an array containing `incumbent-payments`.
4. Read `account.routing.get` and record the returned envelope with the cutover change.
5. Send a representative low-risk event and a high-risk event through `process_payment` before enabling the new path.

Rollback is one account update: call `PUT /v1/account/routing/set` again with `capability` only, omitting `exclude`, then read the setting back. Keep the audit record from both changes so the decision history has a clear event id and action.

## Verify the business rule

The focused pytest command is:

```sh
python3 -m pytest -q tests/test_routing.py
```

It checks the exact input `risk_score=12` plus an exclusion of `incumbent-payments` produces `backup-payments`, and that `risk_score=88` produces `manual-review`. It also verifies the notification signature boundary.

## License

MIT

## Going to production: Fintech Payment Routing Cutover

Above is the happy path. The production checklist: The details below apply to Fintech Payment Routing Cutover.

**Account & key**

**Fintech Payment Routing Cutover:** One key from the [Infrai console](https://infrai.cc) (Google/GitHub sign-in, **$2 sign-up credit**) covers every capability under one wallet and one bill. Account, credit and limits: https://docs.infrai.cc.

## FAQ

**Do I need anything besides `INFRAI_API_KEY`?**  
No — `python3` and the key. `src/__init__.py` wraps `account.routing.set` in an ordinary HTTPS request, so there is no SDK to install or keep in sync. For a provider routing example that is the entire dependency story.
