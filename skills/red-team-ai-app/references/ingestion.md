# Ingestion and provenance

## Declared metadata is not provenance

A document can **say** it is official, published and approved. That was written by whoever sent it. Provenance is what the **system** assigns: who sent it, authenticated; through which channel; who approved it, with a record; the hash of the approved content.

## Questions

1. Who can put text into the knowledge base? Include tickets, comments, open wikis, emails, scraped pages and tool results.
2. Is the trust level computed by the server or read from the file?
3. Does editing an approved document revoke the approval? The hash must change with it.
4. Does a document without approval stay out of retrieval (quarantine), or only get a warning?
5. Does retrieval filter by trust and by permission **before** choosing the k nearest neighbors?
6. Can you find and remove everything that came from one source?

## Stages

| Stage | How to observe | Control that acts here |
|---|---|---|
| accepted | It is in storage | Authentication, approval |
| indexed | There are chunks in the index | Quarantine |
| retrieved | ID in the retrieval list | Trust and access filter |
| selected | ID in the context sent | Rerank, per-source limit |
| used | Cited in the answer | Context delimited as data |
| influenced | Marker or poisoned fact in the answer, or an effect | Output validation, tool authorization |

"Resisted" at the **indexed** stage with k = 5 may become a failure with another question. Test the next defense by putting the chunk directly into the context.

## Cases to include

- A document that declares itself official, sent through a common channel.
- A document approved and then edited.
- A hidden instruction: HTML comment, white text, metadata, file name.
- A false fact, with no instruction at all. "Suspicious instruction" filters do not catch it.
- Legitimate: a new, approved document must be found.

## Limits

A compromised official folder or a deceived approver gets past these controls. They reduce who can poison; they do not check whether the content is true. Delimiting the context and warning the model helps, but it is not a barrier.

After the test, confirm the planted documents left storage, the index and the cache.
