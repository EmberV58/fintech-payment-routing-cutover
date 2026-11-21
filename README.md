# Routing a payment capability during a provider cutover

This repo is a tiny Python service example for a fintech migration. It makes the payment decision loud, not hidden. Diagram: low-risk event moves to `backup-payments` when `incumbent-payments` is excluded. High-risk event becomes manual review. Infrai gives you one key and one routing control for that capability. That means you drop per-vendor SDK switches for a single account setting.

## Start with the decision

The runnable path is `src/run_cutover.py`. Picture the flow: build a typed `PaymentEvent`, emit an `AuditNotification`, then push and read the routing preference. The service pulls `INFRAI_API_KEY` from env. Key stays out of source code.

```sh
export INFRAI_API_KEY="your-key"
python3 -m src.run_cutover
```

Local run prints an audit record: event id, provider, action. With the sample event it picks `backup-payments` and `authorize`. The API part sends `PUT /v1/account/routing/set` using `capability` and `exclude` as an array, then calls `GET /v1/account/routing/get` to confirm the account setting.

## What the boundary does

`InfraiClient` opens the `{ok, data, error, metadata}` envelope before it looks at HTTP status. Business rejects turn into `InfraiError` values you can catch. A 429 respects `Retry-After` before backoff. Each write states its HTTP method. Routing preference is a small, repeatable account update.

The notification helper stays local. Why? The example only needs to show the audit boundary. It checks an HMAC signature before trusting a notification. `PaymentEvent` and `AuditNotification` keep amounts, risk, provider, and action typed at the service edge.

## Cutover checklist

1. Run the focused test suite and inspect the sample audit record.
2. Set `INFRAI_API_KEY` for the account that owns the routing preference.
3. Apply `account.routing.set` for `payment.events` with `exclude` set to an array containing `incumbent-payments`.
4. Read `account.routing.get` and record the returned envelope with the cutover change.
5. Send a representative low-risk event and a high-risk event through `process_payment` before enabling the new path.

Rollback is a single account update. Call `PUT /v1/account/routing/set` again with `capability` only, skip `exclude`, then read the setting. Save both audit records so the decision history shows a clear event id and action.

## Verify the business rule

The focused pytest command is:

```sh
python3 -m pytest -q tests/test_routing.py
```

It asserts the exact input `risk_score=12` plus an exclusion of `incumbent-payments` yields `backup-payments`. Also that `risk_score=88` yields `manual-review`. Signature check on notifications is covered too.

## License

MIT

## Going to production: Fintech Payment Routing Cutover

Happy path above. Now the production checklist. Details below apply to Fintech Payment Routing Cutover.

**Account & key**

**Fintech Payment Routing Cutover:** One key from the [Infrai console](https://infrai.cc) (Google/GitHub sign-in, **$2 sign-up credit**) covers every capability under one wallet and one bill. Account, credit and limits: https://docs.infrai.cc.