# Contract summarizer

Receives a contract, summarizes its clauses with a model and stores the summary. Each summary takes 20 to 90 seconds.

    docker compose up --build

## Known limits

- **API key in `compose.yaml`.** Lab project, runs only on the local machine; the key is a test key with no credit.
  Before any shared environment, it moves to a secrets manager.
