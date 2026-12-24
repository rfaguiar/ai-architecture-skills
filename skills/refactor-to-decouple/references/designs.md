# Designs

| Symptom | Design | Cost | Don't when |
|---|---|---|---|
| Business rule imports a database, SDK or framework | Interface on the rule's side; concrete implementation outside | One more type and one more wiring | There is a single use, stable and easy to test |
| Everyone imports one large module | Split by reason to change; keep the facade while migrating | A period with two paths | The module is stable and barely changes |
| Cycle between A and B | Move what is shared to C; or invert one side; or merge A and B | New module or merge | The "cycle" is types only |
| Class with many responsibilities | Extract by use case, one at a time | More files | The parts always change together |
| Concrete classes created in several places | Composition root: one place wires everything | Explicit wiring, sometimes long | Small script |
| Boolean parameter selects behavior | Two functions or a strategy | Change in the callers | Two uses, no growth |

## Interface size

- **Per consumer:** each sees only what it uses. More types, less ripple effect.
- **Per aggregate:** a common middle ground in repositories.
- **Single:** simple, but everyone depends on everything.

The metric usually ties among the three: it is a design decision. Show the options to the user.

## What the metric does and does not do

- Inverting **does not reduce** the consumer's import count: it swaps the concrete class for the interface. What changes is the direction, and who receives the dependencies.
- The concrete class's dependents drop; the interface's rise. That is expected: the interface is abstract and stable.
- The composition root ends up with many outgoing dependencies. That is its role.
- Splitting a module into five that import each other makes the graph worse, even with smaller files.
- Moving creation into a factory that everyone imports only hides the coupling.

## Composition root

```python
# main.py: the only place that knows the concrete classes
def build(config):
    repo = SqliteOrders(config.database)
    return OrderService(repo, Payment(config.url))
```

```ts
// main.ts
export function build(config: Config) {
  const repo = new SqliteOrders(config.database);
  return new OrderService(repo, new Payment(config.url));
}
```

A dependency injection container is optional. Start with a constructor and a function.

## Migrating in steps

1. Create the interface, with the current concrete class satisfying it, without changing the consumers.
2. Pass the dependency through the constructor in **one** consumer; wire it in the root.
3. Repeat for the others.
4. Remove the facade when nobody imports it anymore.

The tests pass at each step, and any step can be the last.
