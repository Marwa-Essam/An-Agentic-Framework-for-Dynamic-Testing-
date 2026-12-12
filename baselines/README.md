# Baselines (EvoMaster, Schemathesis) - fair-comparison protocol

Rules that make the comparison defensible:
1. **Same target, same spec**: both tools read the spec served by the mock (`/openapi.json`, always the current version).
   Do NOT hand them a reduced spec.
2. **Same metric for all three systems**: `pass_rate = tests returning the expected 2xx / total generated tests`,
   computed from the tool's own executable output, not from a summary line.
3. **Repeat stochastic tools**: EvoMaster >= 5 runs with different `--seed`; report mean and std.
4. **Equal budget**: record wall-clock time and (for LLM agents) tokens for every system.
5. Auth: give baselines the token through their official config (EvoMaster `auth:` in em.yaml, Schemathesis `-H`),
   and say so in the paper.

Start the mock first:  `python main.py serve`
