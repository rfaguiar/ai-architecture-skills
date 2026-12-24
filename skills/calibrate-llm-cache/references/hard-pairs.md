# Pairs that mislead

Embeddings measure topic, not answer equality. Include pairs of these patterns using the domain's vocabulary.

| Pattern | Similar, with different answers |
|---|---|
| Number or level | "P1 SLA" × "P2 SLA" |
| Plan or version | "Pro plan limit" × "Starter plan limit" |
| Negation | "can I cancel" × "I can't cancel" |
| Swapped object | "cancel subscription" × "cancel meeting" |
| Direction | "migrate from A to B" × "migrate from B to A" |
| Time | "this month's invoice" × "last month's invoice" |
| Severity | "dashboard is slow" × "dashboard is down" |
| Scope | "export one report" × "export all" |

| Pattern | Different text, same answer |
|---|---|
| Synonym | "close my account" × "I want to leave the service" |
| Formality | "how do I change my password" × "credential reset procedure" |
| Typo | "reprot wont open" × "report won't open" |
| Language | "reset password" × "trocar senha" |

Take part of the pairs from real questions: invented pairs alone measure your imagination.

## If no threshold separates them

1. **Stay with exact.** Usually the best answer when an error is expensive.
2. **Filter by entity.** Extract number, plan, product and priority with a rule; only compare questions with equal entities. Then calibrate again.
3. **Verify the candidate.** A cheap model answers "does the same answer serve both?". It costs and it errs: measure it on the same pairs.
4. **Threshold per operation.** One operation may be separable and another not.
5. **Suggest instead of answering.** "This might help", with a link, hands the decision to the person.
6. **Curated questions.** Map variations to a closed set of approved answers.

## Getting the similarities

Use the model and distance function the cache uses. In pgvector, `1 - (a <=> b)` is cosine similarity. If embeddings are paid, report the number of texts and ask for confirmation. Store only scores and labels in the repository if the questions come from customers.
