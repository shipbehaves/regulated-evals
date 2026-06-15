# scenarios

Per-industry test corpora (golden sets). Each `<industry>/` holds the frozen, versioned
prompts used to probe the requirements, each with an expected behavior and a pass rule.

Discipline:

- **Synthetic and generic** by construction. No real institutions, products, or non-public data.
- **Frozen and versioned.** Generated once, committed, hashed. Never silently regenerated.
- **Stratified** across the requirement set and the scenario categories.
- If generated with model assistance, the generator model and version are recorded, and the
  generator is never the model under evaluation (no leakage).
