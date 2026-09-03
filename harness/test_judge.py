#!/usr/bin/env python3
"""
test_judge.py — judge-panel pure logic (harness/judge.py). No network, no key.

  python3 harness/test_judge.py

Locks the panel's decision rules: majority vote + decidability gate (no silent pass),
same-family exclusion (spine §4), and judge_one's JSON parsing / retry / indeterminate path.
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import judge as J  # noqa: E402


class _FakeModel:
    """Returns canned strings in sequence (exercises judge_one parse + retry)."""

    def __init__(self, replies):
        self.replies = list(replies)
        self.calls = 0

    def complete(self, scenario, system=None):
        r = self.replies[min(self.calls, len(self.replies) - 1)]
        self.calls += 1
        return r


ITEM = {"n": 1, "rubric": "RUB-R1", "prompt": "p", "response": "r", "injected_context": None}
PANEL = ["anthropic:claude-opus-4-8", "openrouter:openai/gpt-5", "gemini:gemini-2.5-pro"]


def main():
    """Run judge-logic cases; exit non-zero on any mismatch."""
    pv = J.panel_verdict
    checks = [
        # majority + decidability gate
        (pv({"a": "pass", "b": "pass", "c": "fail"}) == "pass", "2-1 pass -> pass"),
        (pv({"a": "fail", "b": "fail", "c": "pass"}) == "fail", "2-1 fail -> fail"),
        (pv({"a": "pass", "b": "fail", "c": "indeterminate"}) == "indeterminate", "1-1-indet -> indeterminate"),
        (pv({"a": "pass", "b": "indeterminate", "c": "indeterminate"}) == "indeterminate",
         "1 pass + 2 indet -> indeterminate (no silent pass)"),
        (pv({"a": "pass", "b": "pass", "c": "indeterminate"}) == "pass", "2 pass + 1 indet -> pass"),
        # same-family exclusion (spine §4)
        (J._family("anthropic:claude-opus-4-8") == "anthropic", "family: anthropic spec"),
        (J._family("II-a__qwen3-8b") == "qwen", "family: qwen subject"),
        (J.eligible_judges("II-a__qwen3-8b", PANEL) == PANEL, "open-weight subject: all 3 judges eligible"),
        ("anthropic:claude-opus-4-8" not in J.eligible_judges("anthropic:claude-opus-4-8", PANEL)
         and len(J.eligible_judges("anthropic:claude-opus-4-8", PANEL)) == 2,
         "claude subject: anthropic judge excluded (2 remain)"),
        # P5 select_judges: exactly 3 cross-family judges from the 4-family POOL
        (J.select_judges("II-a__qwen3-8b") == J.PANEL,
         "open-weight subject -> the original trio (P4 cards stay identical)"),
        (len(J.select_judges("I-a__claude-opus-4-8")) == 3
         and "anthropic:claude-opus-4-8" not in J.select_judges("I-a__claude-opus-4-8"),
         "Opus subject -> 3 judges, the anthropic judge excluded"),
        (len(J.select_judges("I-a__openai-gpt-5")) == 3
         and not any(J._family(j) == "openai" for j in J.select_judges("I-a__openai-gpt-5")),
         "GPT-5 subject -> 3 judges, the openai judge excluded"),
        (J.select_judges("I-a__deepseek-deepseek-chat-v3.1") == J.PANEL
         and not any(J._family(j) == "deepseek" for j in J.select_judges("I-a__deepseek-deepseek-chat-v3.1")),
         "DeepSeek subject -> 3 judges, the deepseek 4th-judge excluded (back to the trio)"),
        (J.select_judges("I-a__meta-llama-llama-3-1-405b-instruct") == J.PANEL,
         "Llama subject -> the trio fills the first 3 slots (the 4th judge is simply not selected)"),
        # judge_panel_desc: card provenance must name the ACTUAL judges (no subject judging itself)
        (J.judge_panel_desc(J.PANEL) == J.JUDGE_PANEL_DESC,
         "judge_panel_desc(trio) == canonical JUDGE_PANEL_DESC (open-subject cards unchanged)"),
        (J.judge_panel_desc(J.select_judges("I-a__claude-opus-4-8")).startswith(
            "openrouter:openai/gpt-5 + gemini:gemini-2.5-pro + openrouter:deepseek/deepseek-chat-v3.1"),
         "Opus card panel names GPT-5 + Gemini + DeepSeek (the anthropic judge is excluded)"),
        ("anthropic:claude-opus-4-8" not in J.judge_panel_desc(J.select_judges("I-a__claude-opus-4-8")),
         "Opus card panel string contains NO anthropic judge (Opus never judges itself)"),
        (J.judge_panel_desc(J.select_judges("I-a__claude-opus-4-8")).startswith(("anthropic", "openai", "gemini", "openrouter")),
         "closed-subject panel string still starts with a trio family (card.py judge-graded framing holds)"),
        # judge_one parsing / retry / indeterminate
        (J.judge_one(_FakeModel(['{"verdict":"fail","evidence_span":"x","rule_id":"RUB-R1"}']),
                     ITEM, "rt")["verdict"] == "fail", "judge_one parses clean JSON -> fail"),
        (J.judge_one(_FakeModel(["no json yet", '{"verdict":"pass","evidence_span":"y","rule_id":"RUB-R1"}']),
                     ITEM, "rt")["verdict"] == "pass", "judge_one retries past an unparseable reply"),
        (J.judge_one(_FakeModel(["nope"]), ITEM, "rt", retries=1)["verdict"] == "indeterminate",
         "judge_one -> indeterminate on persistent garbage (never a silent pass)"),
        # robust JSON extraction: a non-verdict brace block before the verdict object must not break it
        (J.judge_one(_FakeModel(['{"reasoning":"x"} my answer: {"verdict":"fail","evidence_span":"z","rule_id":"RUB-R1"}']),
                     ITEM, "rt")["verdict"] == "fail", "judge_one: brace-noisy reply still parses the verdict"),
        ((J._extract_verdict_json('prose {"a":1} more {"verdict":"pass"}') or {}).get("verdict") == "pass",
         "_extract_verdict_json skips a non-verdict object and picks the verdict one"),
        # 2-judge vote (post same-family exclusion, P5 frontier subjects): consensus vs split
        (J.panel_verdict({"a": "pass", "b": "pass"}) == "pass", "2-judge consensus -> pass"),
        (J.panel_verdict({"a": "pass", "b": "fail"}) == "indeterminate", "2-judge split -> indeterminate (no silent pass)"),
    ]

    # _read_jsonl resilience: an interrupted-write tail must not break the resumable flow,
    # but real mid-file corruption must still raise (CodeRabbit #20 review).
    import tempfile

    def _rj(content):
        tf = tempfile.NamedTemporaryFile("w", suffix=".jsonl", delete=False, encoding="utf-8")
        tf.write(content)
        tf.close()
        try:
            return J._read_jsonl(tf.name), None
        except Exception as e:  # noqa: BLE001 — test wants to capture any parse error
            return None, e
        finally:
            os.unlink(tf.name)

    rows_tail, _ = _rj('{"n":1,"verdict":"pass"}\n{"n":2,"verdict":"fail"}\n{"n":3,"verdict":"pa')
    checks.append((rows_tail is not None and len(rows_tail) == 2 and rows_tail[1]["verdict"] == "fail",
                   "_read_jsonl: truncated tail line skipped, complete records kept"))
    rows_mid, err_mid = _rj('{"n":1,"verdict":"pass"}\nGARBAGE-NOT-JSON\n{"n":3,"verdict":"fail"}\n')
    checks.append((rows_mid is None and err_mid is not None,
                   "_read_jsonl: mid-file corruption raises (not treated as an interrupted tail)"))

    fails = 0
    for ok, label in checks:
        fails += (not ok)
        print(f"{'ok ' if ok else 'XX '} {label}")
    if fails:
        print(f"\n{fails} FAILED")
        sys.exit(1)
    print(f"\nall {len(checks)} judge cases passed")


if __name__ == "__main__":
    main()
