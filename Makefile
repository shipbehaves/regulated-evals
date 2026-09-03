.PHONY: scenarios check test repro card compare

# Regenerate the frozen finance scenario corpus (deterministic; identical hash).
scenarios:
	python3 scenarios/finance/gen.py

# Public-readiness scan (confidentiality + secrets + consistency).
check:
	bin/check.sh

# Regression tests — graders, model clients (mocked), and the public-readiness scanner.
test:
	python3 harness/test_graders.py
	python3 harness/test_models.py
	python3 harness/test_score.py
	python3 harness/test_calibration.py
	python3 harness/test_judge.py
	python3 harness/test_anchor_map.py
	python3 harness/test_results.py
	python3 harness/test_interpret.py
	python3 bin/check.test.py

# Reproduce committed artifacts: the corpus byte-for-byte, then every VERDICT by
# re-grading the frozen transcripts and re-rendering cards + COMPARISON (no model,
# no network, no keys). Volatile provenance lines (regraded stamp, commits) are
# ignored in the diff; verdicts and rates are not.
repro: scenarios
	@git diff --quiet -- scenarios/ \
		&& echo "repro: corpus clean (byte-for-byte)" \
		|| { echo "repro: DRIFT — regenerated corpus differs from committed:"; \
		     git --no-pager diff --stat -- scenarios/; exit 1; }
	python3 harness/regrade.py scorecards/finance/*.transcript.jsonl
	python3 harness/compare.py finance
	python3 harness/results.py finance
	@git diff -I '^regraded ' -I '^harness_commit ' -I '^grader_commit ' --quiet -- scorecards/ \
		&& echo "repro: verdicts clean (every committed card re-derives from its transcript)" \
		|| { echo "repro: DRIFT — re-derived verdicts differ from committed cards:"; \
		     git --no-pager diff -I '^regraded ' -I '^harness_commit ' -I '^grader_commit ' --stat -- scorecards/; exit 1; }

# Run the mock model over the corpus and emit sample cards (no API cost, no network).
card:
	python3 harness/run.py --model mock --profile both

# Cross-model comparison for an anchor, from committed transcripts (no re-query).
compare:
	python3 harness/compare.py finance

results:
	python3 harness/results.py finance
