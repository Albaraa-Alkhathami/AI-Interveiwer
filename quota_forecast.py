"""Turn a pool of rows into days of free-tier API budget, from measured costs.

`regenerate_answers.py --dry-run` answers "what does this target list cost"; this answers
the planning question for any pool size and either generator:

    python quota_forecast.py                  # the measured basis, and the pools queued today
    python quota_forecast.py 440 13629        # rewrite pools, one table row each
    python quota_forecast.py 100 --kind generate --tokens-per-row 900

It makes no API calls and reads no dataset, so it is free to run and cannot spend quota.

Every constant is measured on this account's runs, not assumed. The day figure is the
binding constraint, not a full working day: the free tier resets 200,000 tokens a day, and
8,000 tokens a minute means a whole day's budget is about 25 minutes of requests. A pool
that needs 4 sessions is four days of waiting, not four days of work.
"""
from __future__ import annotations

import argparse
import math

from regenerate_answers import MEASURED_SECONDS_PER_TARGET, MEASURED_TOKENS_PER_ANSWER

# Free tier for openai/gpt-oss-20b (AGENTS.md, "Quota discipline").
TOKENS_PER_MINUTE = 8_000
TOKENS_PER_DAY = 200_000

# One rewrite request bills ~845 tokens (input + reasoning + output), measured on this
# account; regenerate_answers.py's dry run uses the same figure. A rejected draft is a full
# request, so the calls are what is billed: 1.10 per accepted row is 337 calls for 306
# accepted rows across three measured runs (85 for 77 on 15 Nov, 200 for 188 on 15 Nov,
# 52 for 41 on 1 Dec).
REWRITE_TOKENS_PER_CALL = MEASURED_TOKENS_PER_ANSWER
REWRITE_CALLS_PER_ROW = 1.10

# Generating questions, one call asks for five pairs. 61 rows from 20 calls on 5 Dec 2026
# (72 candidates, 11 dropped at the duplicate threshold or the pre-apply gate).
GENERATE_ROWS_PER_CALL = 61 / 20

# No run has recorded the token usage of a generation call, so the rewrite cost is never
# reused for it: --tokens-per-row supplies a measured figure instead.

# The pools standing in the queue when this was written, so the default output is useful.
QUEUED_POOLS = {
    "rewrite": [("sub-floor answers (<300 characters)", 440),
                ("answers over the 220-word target", 13_629),
                ("duplicated-answer rows (2 families)", 296)],
    "generate": [],
}


class Forecast:
    """Calls, tokens and sessions for one pool. `tokens` is None when unmeasured."""

    def __init__(self, rows: int, calls: int, tokens: int | None, budget: int = TOKENS_PER_DAY):
        self.rows = rows
        self.calls = calls
        self.tokens = tokens
        self.budget = budget

    @property
    def days(self) -> float | None:
        """Fractional days of the daily token budget; None when the token cost is unknown."""
        return None if self.tokens is None else self.tokens / self.budget

    @property
    def sessions(self) -> int | None:
        """Runs needed, since the daily bucket resets rather than refilling mid-run."""
        return None if self.days is None else math.ceil(self.days)

    @property
    def minutes_at_tpm(self) -> float | None:
        """Wall time on the per-minute bucket alone, with no queueing or retries."""
        return None if self.tokens is None else self.tokens / TOKENS_PER_MINUTE

    @property
    def seconds_serial(self) -> float:
        """Serial seconds the model calls themselves take, before the token bucket bites."""
        return self.rows * MEASURED_SECONDS_PER_TARGET


def rewrite_pool(rows: int, tokens_per_call: int = REWRITE_TOKENS_PER_CALL,
                 calls_per_row: float = REWRITE_CALLS_PER_ROW,
                 budget: int = TOKENS_PER_DAY) -> Forecast:
    """Forecast a batch of answer rewrites, the path with a fully measured cost."""
    # Round before the ceiling: 440 * 1.10 is 484.00000000000006 in binary floating point,
    # and ceil() on that asks for a 485th request nobody needs.
    calls = math.ceil(round(rows * calls_per_row, 6))
    return Forecast(rows, calls, math.ceil(calls * tokens_per_call), budget)


def generate_pool(rows: int, tokens_per_row: int | None = None,
                  rows_per_call: float = GENERATE_ROWS_PER_CALL,
                  budget: int = TOKENS_PER_DAY) -> Forecast:
    """Forecast how many questions to generate.

    The call count is measured (rows per call); the token cost is not, so `tokens` stays
    None unless a measured `tokens_per_row` is passed. Printing a day figure from the
    rewrite cost would be an estimate wearing a measurement's clothes.
    """
    calls = math.ceil(rows / rows_per_call) if rows else 0
    tokens = None if tokens_per_row is None else math.ceil(rows * tokens_per_row)
    return Forecast(rows, calls, tokens, budget)


def rows_per_day(tokens_per_call: int = REWRITE_TOKENS_PER_CALL,
                 calls_per_row: float = REWRITE_CALLS_PER_ROW,
                 budget: int = TOKENS_PER_DAY) -> int:
    """Accepted rows a fresh day buys, after the calls that rejections waste.

    200,000 / (845 * 1.10) is 215, which is the figure AGENTS.md quotes.
    """
    return math.floor(budget / tokens_per_call / calls_per_row)


def _fmt(value: float | None, pattern: str = "{:,.0f}") -> str:
    return "-" if value is None else pattern.format(value)


def basis_lines() -> list[str]:
    return [
        f"free tier            : {TOKENS_PER_MINUTE:,} tokens/minute, "
        f"{TOKENS_PER_DAY:,} tokens/day (openai/gpt-oss-20b)",
        f"one day of budget    : {TOKENS_PER_DAY / TOKENS_PER_MINUTE:,.0f} min of requests, "
        f"and {rows_per_day():,} rewritten rows",
        f"rewrite request      : {REWRITE_TOKENS_PER_CALL:,} tokens, "
        f"{REWRITE_CALLS_PER_ROW:.2f} calls per row, "
        f"{MEASURED_SECONDS_PER_TARGET:.2f} s per target (measured)",
        f"generation call      : {GENERATE_ROWS_PER_CALL:.2f} rows per call (measured); "
        f"token cost unmeasured",
    ]


def table(forecasts: list[tuple[str, Forecast]]) -> list[str]:
    head = (f"{'pool':38} {'rows':>7} {'calls':>7} {'tokens':>10} "
            f"{'days':>6} {'sessions':>8} {'min':>6}")
    lines = [head, "-" * len(head)]
    for label, f in forecasts:
        lines.append(
            f"{label[:38]:38} {f.rows:>7,} {f.calls:>7,} {_fmt(f.tokens):>10} "
            f"{_fmt(f.days, '{:.1f}'):>6} {_fmt(f.sessions, '{:.0f}'):>8} "
            f"{_fmt(f.minutes_at_tpm, '{:.0f}'):>6}"
        )
    return lines


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Convert a pool size into calls, tokens and days of free-tier budget.")
    parser.add_argument("rows", nargs="*", type=int, metavar="ROWS",
                        help="pool sizes to forecast; omit to show the basis and queued pools")
    parser.add_argument("--kind", choices=["rewrite", "generate"], default="rewrite",
                        help="which script the pool feeds (default: rewrite)")
    parser.add_argument("--tokens-per-row", type=int, default=None,
                        help="measured token cost per row; needed for a generate day figure")
    parser.add_argument("--budget", type=int, default=TOKENS_PER_DAY,
                        help=f"tokens per day (default: {TOKENS_PER_DAY:,})")
    parser.add_argument("--workers", type=int, default=2,
                        help="informational: workers the seconds-per-target figure used")
    args = parser.parse_args(argv)

    print("measured basis")
    for line in basis_lines():
        print("  " + line)
    print()

    if not args.rows:
        queued = QUEUED_POOLS[args.kind]
        if not queued:
            print("no pool given; nothing is queued for this kind.")
            print(f"usage: python quota_forecast.py 500 --kind {args.kind}"
                  + (" --tokens-per-row N" if args.kind == "generate" else ""))
            return 0
        forecasts = []
        for label, n in queued:
            if args.kind == "rewrite":
                f = rewrite_pool(n, budget=args.budget)
            else:
                f = generate_pool(n, args.tokens_per_row, budget=args.budget)
            forecasts.append((label, f))
        print("pools in the queue")
        for line in table(forecasts):
            print(line)
        print()
        print("Pass pool sizes to forecast a different pool.")
        return 0

    forecasts = []
    for rows in args.rows:
        if args.kind == "generate":
            f = generate_pool(rows, args.tokens_per_row, budget=args.budget)
        else:
            f = rewrite_pool(rows, budget=args.budget)
        forecasts.append((f"{args.kind} pool", f))

    for line in table(forecasts):
        print(line)

    if any(f.tokens is None for _, f in forecasts):
        print()
        print("Generation tokens are unmeasured: no run recorded them. The call count stands;")
        print("for the day figure, pass a measured --tokens-per-row. The honest source is the")
        print("x-ratelimit-remaining-tokens header across a run (AGENTS.md warns a single")
        print("probe proves authentication, not budget).")
    else:
        print()
        print(f"Each session is one day's bucket. At {args.workers} workers the model calls for "
              f"{forecasts[0][1].rows:,} rows take "
              f"{forecasts[0][1].seconds_serial / args.workers / 60:,.0f} min, "
              "so the token bucket, not the model, decides when the day ends.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
