---
name: test-ai-contracts
description: >
  Writes deterministic contract tests for code that calls an LLM, RAG or agent, using a fake model: consistency
  between fields, refusal, sources, invalid JSON, timeout and interrupted streaming. Use for "test the AI endpoint",
  "tests without spending tokens", "mock the LLM", "unit test for LLM app", "fake model", "flaky AI tests", or when creating
  a route that calls a model. Also use when a test or CI fails sometimes and passes other times: flaky, intermittent,
  random, false red, different result on every run. Does not measure answer quality.
---

# Test the contract of code that uses AI

Test what the **code** guarantees for any model output. Two kinds of test are useless: comparing the text with a fixed sentence, which fails at random; and checking types the schema already guarantees, which never fails. What breaks the product lives between fields: "I couldn't find it" with `has_answer` true, an answer with no source, `debug` exposed.

If the request is to know whether the answer is **good**, that is evaluation, not contract testing: explain the difference and point to `llm-evaluation`, if installed. Do not write a test that judges text.

## Flaky test

When a test passes and fails on its own, the flakiness is a symptom: find the source of randomness before touching the test. Common ones: a random draw in the fake model, a real `sleep` racing a deadline, the clock, set or thread ordering. Prove with repetition (ten runs or more) which combination fails.

Then decide whose defect it is. If the randomly drawn output violates a documented rule (README, schema, docstring), the real model can return it too: the defect is in the production validator, and the flaky test found it. Show the rule with `file:line`, propose the validation in production and ask before changing it. Adjusting only the fake erases the signal.

**Done when** the source of randomness is named; the failing case became a fixed, deterministic test; the violated rule, if any, is validated in production or reported as a defect; and repeated runs pass every time.

## Flow

### 1. Map the contract

Read the route, the schema and the error handling. List inputs, output fields, possible states (answered, refused, asked for clarification, failed) and what the client receives in each.

**Done when** each field and each state has a rule or the mark "free".

### 2. Write the invariants

Read only the section for the system's type in [references/invariants.md](references/invariants.md). Note the origin of each one: code, schema or user. If code and intent diverge, ask.

**Done when** no invariant repeats what the type already guarantees.

### 3. Choose where to cut

| Cut | What it exercises | When |
|---|---|---|
| Provider's HTTP transport | Everything, including the SDK | Preferred if the SDK accepts a test transport or URL |
| Model client | Pipeline, parsing, validation | Default |
| Whole pipeline | Only the API | Route tests |

Cut as close to the provider as possible. A cut that is too high leaves the parsing, where the defect lives, untested. If there is no injection point, propose the smallest one that works and ask before changing production.

**Done when** the choice and what it leaves out are written down.

### 4. Create the fake model

Shapes: good answer; refusal; clarification; invalid JSON; JSON inside Markdown code fences; valid JSON with a missing field or a value outside the list; answer cut off by the token limit; empty answer; 429, 500 and timeout errors; interrupted stream, if there is streaming.

The fake counts calls. That lets you prove an invalid input did **not** call the model and that retries are bounded.

Read [references/python.md](references/python.md) or [references/typescript.md](references/typescript.md).

**Done when** each applicable shape is used in at least one test.

### 5. Write and run

Follow the project's test style and folder. Run with no network and with the key variables empty.

**Done when** the suite runs that way, and every remaining failure is a real, reported defect. Found a defect? Show the failing test and ask before changing production. Do not adjust the test to make it pass.

### 6. Prove the tests fail

Copy the project to a temporary folder and break one invariant at a time: return sources on a refusal, remove the validation, ignore the error.

**Done when** each break brings down at least one test. A break that brings down nothing reveals a shallow test: strengthen it.

## Deliverable

Invariants with their origin, tests, the result of the breaks (which one brought down which test) and the defects found. End with the limit: the fake model proves how the code reacts to each shape, **not** that the real model only returns those shapes. Tests against the real model are marked and left out of the default run.
