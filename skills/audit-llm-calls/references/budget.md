# Budget and limits

## The classic defect

```text
spent = read(customer)        40 concurrent requests read the same value,
if spent < cap: call()        all of them pass,
add(customer, cost)           and the total ends far above the cap.
```

## Reserve, confirm, release

1. **Reserve** the call's maximum cost (input tokens + output `max_tokens`, at the model's price) in **one** atomic operation that fails if it would exceed the cap.
2. **Call.**
3. **Confirm** the real cost and release the remainder. On an error without a charge, release everything.
4. **Expire** forgotten reservations, so a crash does not lock up balance.

```sql
UPDATE budget SET reserved = reserved + :maximum
WHERE customer = :c AND period = :p AND spent + reserved + :maximum <= cap;
-- zero rows changed = refuse or degrade
```

Mandatory test: N concurrent requests with balance for K; exactly K pass.

Without `max_tokens`, the reservation has no bound. Retries and fallbacks also spend: they go into the count. If the limit can be slightly exceeded, say by how much: concurrent calls × maximum cost of each.

## Product owner's decisions

| Question | Why |
|---|---|
| Which value and period? | There is no reasonable default |
| Per customer, feature, team or step? | It defines the account key |
| What happens when exceeded: refuse, smaller model, cache, queue? | It is customer experience |
| Who gets notified, and at what point before the cap? | |
| Who can release more? | |

If there is no answer, deliver the mechanism with the value **required** in the configuration: the application does not start without it.

## Record

One line per call: customer, feature, model that answered, input, output and cached tokens, cost, price used and its date, result. Failures and cancelled calls are included too. Compare the total with the provider's invoice: the difference reveals calls outside the map.

## Finding where the spend comes from

Group by feature, model and day, in that order. Separate **more calls** from **bigger calls**: the first points to retries, loops or usage; the second, to context that grew. Compare with the date of each deploy.
