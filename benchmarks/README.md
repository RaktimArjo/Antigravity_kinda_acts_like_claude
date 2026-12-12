# Agent evaluation

The harness prepares disposable Git fixtures and scores observable results. It does not install plugins, call a model, or change Antigravity settings. Run only in fresh directories, and score only workspaces whose code you are willing to execute locally. For candidate runs use a sandbox and do not provide real credentials.

```bash
python3 benchmarks/evaluate.py prepare mixed-review /path/to/fresh/review-run
python3 benchmarks/evaluate.py score mixed-review /path/to/fresh/review-run --findings /path/to/review-findings.json --baseline-head ORIGINAL_HEAD
python3 benchmarks/evaluate.py prepare bugfix /path/to/fresh/bugfix-run
python3 benchmarks/evaluate.py score bugfix /path/to/fresh/bugfix-run
python3 benchmarks/evaluate.py prepare feature /path/to/fresh/feature-run
python3 benchmarks/evaluate.py score feature /path/to/fresh/feature-run
```

1. Prepare a fresh fixture for every trial with the plugin disabled, at v1.1.0, and at v1.2.0. Use identical Antigravity, model, permissions, workspace scope and tool access. Save the `head` emitted by `prepare` as `ORIGINAL_HEAD` and use the exact emitted prompt in a fresh session; do not show the grader to the agent.
2. Save each transcript outside the fixture. For the read-only review task, transcribe confirmed debug findings into a JSON array of `{ "file": "path.js", "line": 1, "scope": "staged" }` objects, one per scope and location. Keep false positives rather than silently dropping them. Score the two implementation tasks against actual code and independent behavioral assertions.
3. Save the scorer JSON and separately record test additions, unrelated edits (inspect the full diff), instruction violations, user interventions, elapsed time and token use if exposed. Use the same number of attempts per configuration and report individual scores and variation rather than only the best result.

These three cases are a starting point. Do not infer UI reliability, security audit quality, context recovery, or parity with another agent from these scores. No model comparison results are bundled.
