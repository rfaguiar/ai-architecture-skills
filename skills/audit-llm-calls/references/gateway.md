# AI gateway

## When it pays off

| Situation | Prefer |
|---|---|
| One application, one provider | Your own interface with one function per capability |
| One application, several providers | A library behind that interface |
| Several applications, keys and spend scattered | Gateway |

What gets worse with a gateway: one more network hop, a single point of failure, a master key to protect and a service to keep updated.

## Logical name

The application asks for a capability ("quick-summary"), and the gateway picks the physical model. If the code still says the model name, the gateway decoupled nothing. Names by use hold up better than "strong" and "cheap", which change meaning.

Swapping the model behind the name changes the behavior for whoever uses it: run the evaluation first.

## What to audit

- [ ] A key per application, with a limit and allowed models; the master key is in no application.
- [ ] The end customer's identity comes from the authenticated application, not from a free-form field.
- [ ] Retries in one layer only, in the gateway **or** in the application.
- [ ] The fallback is visible: the application knows which model answered.
- [ ] An option that drops unsupported parameters (`drop_params` in LiteLLM) is a conscious decision: it can silently remove the output schema.
- [ ] More than one replica; limits kept in shared storage, not in each replica's memory.
- [ ] Defined behavior if the gateway goes down.
- [ ] Gateway logs do not store prompts, or store them with a defined retention and access.
- [ ] Version pinned by digest and updates tracked: it holds every key.
- [ ] The features in use are in the licensed edition. Check the current license.

Confirm option names in the documentation for the installed version.
