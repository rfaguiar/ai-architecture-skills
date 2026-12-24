# Question service

`docker compose up --build` and then:

    curl -X POST localhost:8000 -H "X-Account: acme" -d '{"question": "what is the deadline for the pro plan"}'

Support receives complaints by account and by the `run_id` returned in every answer.
