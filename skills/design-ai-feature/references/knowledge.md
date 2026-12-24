# Knowledge source

## Questions

1. Does the user want a **value** (balance, status) or an **explanation**? Values come from SQL or an API.
2. How many pages or tokens does the knowledge base have? How much does it grow per year?
3. How often does it change, and how soon must a change take effect?
4. Can everyone see everything? If not, is permission per document, customer or role?
5. Are there versions and conflicting documents? Which one wins?
6. Does the answer need to cite its source?
7. What happens when the answer is not in the base?
8. Who fixes a wrong document?
9. Do questions ask for a passage or for the whole set ("list all")?
10. Who will measure whether retrieval gets it right?

## Comparison

| | Direct context | RAG | SQL or API | Off-the-shelf product |
|---|---|---|---|---|
| Fits | Small, stable base | Large, living base with permissions | Exact, current data | Common need, little differentiation |
| Setup | Hours | Weeks, plus ongoing maintenance | Depends on access | Contract and integration |
| Main risk | Cost per call; attention gets diluted | Wrong chunk, stale index, permissions | Wrong or overly broad query | Data leaves, little control |
| Permissions | Build the context per user | Filter before retrieval | The system's own | The vendor's |

**Quick math:** a page of text is roughly 400 to 700 tokens; measure with the model's tokenizer. Forty pages come to about 16 to 28 thousand tokens, which fits in the window of many current models. The provider's prefix caching lowers the cost of repeating the same base. Compare with a quality measurement, not just with the window size.

Start with direct context when it fits, and move to RAG if size, cost or permissions require it. The reverse path is rare and expensive.

## Common combinations

- An explanation from RAG with a value from the API, in the same answer. Say where each came from.
- Frequent questions with an approved answer; everything else goes to RAG or to a person.
- Text-to-SQL: read-only, restricted views, a row limit and the user's identity.

## Buying

Ask where the data lives, for how long, whether it trains models, how to export it and what happens when you leave. Compare against the cost of **maintaining**, not only of building.
