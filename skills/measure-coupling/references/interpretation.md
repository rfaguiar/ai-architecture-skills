# Interpreting the metrics

| Measure | Formula | Question |
|---|---|---|
| Ca | how many modules depend on this one | Who breaks if I change this? |
| Ce | how many this one depends on | Who breaks me? |
| I | Ce / (Ca + Ce) | 0 is stable, 1 is unstable. Neither is a defect |
| A | abstract types / total types | Do others depend on a contract or on an implementation? |
| D | \|A + I − 1\| | Distance from the balance between stable and abstract |
| D × Ca | | Distance weighted by reach. It is the report's order |

`A` counts `Protocol` and `ABC` in Python; `interface` and `abstract class` in TypeScript. In a module with only functions, `A` is 0 by convention and `D` loses meaning: look at Ca, cycles and change frequency.

## Classification

| What you see | Class | What to recommend |
|---|---|---|
| High Ca, concrete, with rules, a database or an external service | **Zone of pain** | Candidate for inversion, starting with what changes most |
| High Ca, only interfaces or a published contract | Stable contract | Nothing. High Ca is expected here |
| High Ca, only types, constants or a utility that does not change | Acceptable stable concrete | Nothing, as long as it does not change. Check the commits |
| Ca 0, high Ce, creates objects and wires the pieces | Composition root | Nothing. Someone needs to know the implementations |
| High Ce and contains business rules | Module that does too much | Split by responsibility |
| Only abstractions, with zero or one use | Unused abstraction | Consider removing; an interface with one implementation and no external boundary is usually excess |
| `index` or `__init__` that re-exports | Facade | Inflates Ca and can create cycles: look at what is behind it |

## Prioritizing

1. Cycles that cross domains. They prevent testing and releasing separately, and can stay the same while D improves.
2. Zone of pain with high Ca and many commits.
3. Zone of pain with high Ca and few commits: record it and wait.
4. High D with Ca of 1 or 2: rarely worth the effort.

## Pitfalls

- **Optimizing D.** A single interface with every database method brings D to zero and keeps everyone tied to everything. The goal is the design.
- **Expecting Ce to drop when inverting.** The module still imports something, now a contract. What changes is the implementation's Ca and the A of the arrow's target.
- **Comparing granularities.** By file and by folder give different numbers.
- **Thinking the root is the problem.** After a good inversion, it ends up with a higher Ce.
- **Duplicated rules** between modules do not show up in the graph and can be worse than an import.
