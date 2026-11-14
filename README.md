# Routing a payment capability during a provider cutover

This repo is a small Python service for a fintech migration. We keep the payment decision visible.

Before: per-vendor SDK switches.
After: one Infrai account setting.

Low-risk event moves to `backup-payments` when `incumbent-payments` is excluded. High-risk event becomes manual review. Infrai supplies one key and one routing control for that capability. You replace SDK switches with a single account setting.

## Start with the decision

Run the path at `src/run_cutover.py`. It builds a typed `PaymentEvent`, makes an `AuditNotification`, then writes and reads the routing preference. The service pulls `INFRAI_API_KEY` from env. Key stays out of source code.

```sh
export INFRAI_API_KEY="your-key"
python3 -m src.run_cutover
```

What do you get? An audit record: event id, provider, action. Sample event picks `backup-payments` and `authorize`. The API call sends `PUT /v1/account/routing/set` with `capability` and `exclude` as an array. Then `GET /v1/account/routing/get` confirms the account setting.

## What the boundary does

`InfraiClient` unwraps the `{ok, data, error, metadata}` envelope before looking at HTTP status. Business rejections turn into `InfraiError` values you can catch. A 429 respects `Retry-After` before you retry with backoff.

Every write states its HTTP method. Routing preference is a tiny, repeatable account update.

The notification helper stays local. We just want to show the audit boundary: check HMAC signature before trusting a notification. `PaymentEvent` and `AuditNotification` keep amounts, risk, provider, action typed at the service edge.

## Cutover checklist

1. Run the focused test suite and inspect the sample audit record.
2. Set `INFRAI_API_KEY` for the account that owns the routing preference.
3. Apply `account.routing.set` for `payment.events` with `exclude` set to an array containing `incumbent-payments`.
4. Read `account.routing.get` and record the returned envelope with the cutover change.
5. Send a representative low-risk event and a high-risk event through `process_payment` before enabling the new path.

Rollback is a single account update. Call `PUT /v1/account/routing/set` with just `capability`, skip `exclude`, then read the setting. Save both audit records so the decision history shows event id and action.

## Verify the business rule

Run this focused pytest:

```sh
python3 -m pytest -q tests/test_routing.py
```

It asserts input `risk_score=12` with `incumbent-payments` excluded yields `backup-payments`. Also `risk_score=88` yields `manual-review`. Signature boundary gets checked too.

## License

MIT

## Going to production: Fintech Payment Routing Cutover

We walked the happy path. Now the production checklist for Fintech Payment Routing Cutover.

**Account & key**

**Fintech Payment Routing Cutover:** Grab one key from the [Infrai console](https://infrai.cc) (Google/GitHub sign-in, **$2 sign-up credit**). It covers every capability under one wallet and one bill. Account, credit and limits: https://docs.infrai.cc.