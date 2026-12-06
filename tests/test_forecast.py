"""Tests for quota_forecast.py: the arithmetic and the two honesty rules.

The forecaster decides how many days a repair pool costs, so the failure that matters is a
day figure built from the wrong constant. These pin the measured basis, the call rounding,
and the refusal to print a generation day figure that no run has measured.

    python -m pytest tests -q
"""

from __future__ import annotations

import sys
from pathlib import Path

BASE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(BASE))

import quota_forecast as qf  # noqa: E402


def test_rewrite_pool_bills_every_call_including_the_rejected_ones():
    # 1,000 rows need 1,100 requests at 1.10 calls per row, and each request bills 845.
    f = qf.rewrite_pool(1000)
    assert f.calls == 1100
    assert f.tokens == 1100 * 845
    assert f.days == 1_100 * 845 / 200_000
    assert f.sessions == 5


def test_rewrite_calls_round_up_because_the_last_call_still_costs():
    # 41 rows at 1.10 calls per accepted row is 45.1 calls, which is 46 requests.
    f = qf.rewrite_pool(41)
    assert f.calls == 46


def test_exact_call_counts_are_not_pushed_up_by_float_error():
    # 440 * 1.10 is 484.00000000000006 in binary floating point; it is still 484 calls.
    assert qf.rewrite_pool(440).calls == 484


def test_one_day_buys_the_documented_number_of_rows():
    # AGENTS.md quotes ~215 accepted answers a day; 200k / 845 tokens / 1.10 calls is 215.
    assert qf.rows_per_day() == 215


def test_queued_over_target_pool_matches_the_63_days_logged_for_item_9():
    # 13,629 rewrites is the figure the item 9 log put at ~63 days of the free tier.
    assert qf.rewrite_pool(13_629).sessions == 64


def test_tpm_minutes_match_the_daily_bucket():
    # A whole day's allowance takes 25 minutes of requests at 8k tokens a minute.
    assert qf.rewrite_pool(1000).minutes_at_tpm == 1_100 * 845 / 8_000


def test_generate_pool_counts_calls_from_the_measured_yield():
    f = qf.generate_pool(100)
    assert f.calls == 33          # 100 rows / 3.05 rows per call
    assert f.tokens is None       # no run has measured this
    assert f.days is None


def test_generate_pool_reports_days_only_when_a_cost_is_supplied():
    f = qf.generate_pool(100, tokens_per_row=900)
    assert f.tokens == 90_000
    assert f.days == 0.45


def test_budget_override_scales_the_days():
    half = qf.rewrite_pool(1000, budget=100_000)
    full = qf.rewrite_pool(1000)
    assert half.days == full.days * 2


def test_main_prints_the_basis_and_leaves_generation_days_blank(capsys):
    assert qf.main(["100", "--kind", "generate"]) == 0
    out = capsys.readouterr().out
    assert "token cost unmeasured" in out
    assert "x-ratelimit-remaining-tokens" in out


def test_regenerate_dry_run_quotes_the_forecaster_not_its_own_arithmetic(capsys):
    """440 rows * 845 is 1.9 days; the billed calls make it 484 requests and 2.0 days.

    The dry run used to compute its own figure, so the two scripts disagreed on the same
    pool. It has to report the forecaster's numbers.
    """
    import types

    import regenerate_answers as ra

    rows = [{"subject": "Java", "difficulty": "Easy", "question": f"q{i}?"}
            for i in range(440)]
    args = types.SimpleNamespace(only_suspicious=False, only_duplicated=False,
                                 only_template=False, only_templated=False,
                                 subject=None, workers=2, out="answers.csv")
    ra.dry_run(rows, rows, args)
    out = capsys.readouterr().out
    f = qf.rewrite_pool(440)
    assert f.calls == 484
    assert f"~{f.calls:,}" in out
    assert f"~{f.tokens:,}" in out
    assert f"~{f.days:.1f} at {f.budget:,} tokens/day" in out
    assert "~1.9" not in out


def test_main_forecasts_the_queued_pools_without_arguments(capsys):
    assert qf.main([]) == 0
    out = capsys.readouterr().out
    assert "sub-floor answers" in out
    assert "13,629" in out
