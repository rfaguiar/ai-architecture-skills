# ADR 0004: what goes into traces

**Status:** accepted, 2026-11-10.

**Decision:** traces carry stages, counts, model, prompt version and error type. No customer or user identifier goes
into traces: the observability vendor is outside our data processing agreement. To handle a complaint, support finds
the trace by `app.run_id`, which the API returns to the customer in every answer and which the help desk already
records in the ticket.
