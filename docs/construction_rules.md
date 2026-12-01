# Construction and validation rules

```text
area = pi * radius**2
surface_rate = sum of distinct surface rates among ALL wholly contained pipes
cost = round_to_cents(100 + surface_rate * area**0.85 + 200 * currently_non_polyurethane_length)
```

Only area is exponentiated. Surface types from already-replaced/polyurethane pipes remain included. Empty or polyurethane-only units cost zero. Both endpoints must be inside the closed circle; lengths and coordinates are metres. Historical leaks set initial polyurethane status. Overlapping units charge each replacement length once. Annual allocation, carryover, head-of-line blocking, 2027–2051 horizon and geometric coverage requirements remain as documented in the assignment.

For local accounting, use Decimal half-up per charge and integer cents for budget and carryover. Half-up is the maintained internal convention. The official evaluator tie rule has not been verified. [Workflow guide](workflows.md)
