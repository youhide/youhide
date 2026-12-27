#!/usr/bin/env python3
"""Render assets/detected.svg from CodersRank's technology activity scores.

The provider reports its own score derived from activity and linked sources.
This is not a framework usage count, language distribution or skill test.
The card displays the actual scores with proportional bars and the date of
the last successful fetch; upstream data may be older.
"""

import math
import os
import sys
from datetime import datetime, timezone

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import codersrank  # noqa: E402
import svg  # noqa: E402

LOGIN = os.environ.get("STATS_LOGIN", "youhide")
OUT = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "assets", "detected.svg")

TOP_N = 12
BAR_X, BAR_W = 330, 620
ROW = 34


def die(msg):
    print(f"generate_detected: {msg}", file=sys.stderr)
    sys.exit(1)


def scored_rows(payload):
    """Return only finite positive provider scores, sorted deterministically."""
    if not isinstance(payload, dict):
        return []
    rows = []
    for name, entry in payload.items():
        if not isinstance(name, str) or not name.strip() or not isinstance(entry, dict):
            continue
        score = entry.get("score")
        if type(score) not in (int, float):
            continue
        try:
            if not math.isfinite(score) or score <= 0:
                continue
        except OverflowError:
            continue
        rows.append((name, score))
    return sorted(rows, key=lambda row: (-row[1], row[0].casefold(), row[0]))


def has_scores(payload):
    return bool(scored_rows(payload))


def fetch():
    data = codersrank.get(LOGIN, "/technologies", has_scores, "technologies")
    if data is None:
        die("could not get usable technologies from CodersRank — keeping the previous card")
    return scored_rows(data)


def score_label(score):
    return f"{score:,.0f}" if score >= 1 else f"{score:.2g}"


def build(rows, fetched_on=None):
    shown = rows[:TOP_N]
    if not shown:
        raise ValueError("no positive technology scores")
    peak = shown[0][1]
    stamp = fetched_on or datetime.now(timezone.utc).date().isoformat()

    body, y = [], 88
    body.append(svg.prompt("codersrank --technologies", y))
    y += 40
    body.append(svg.section(f"CodersRank activity scores · top {len(shown)} of {len(rows)} reported", y))
    y += 28

    for i, (name, score) in enumerate(shown):
        ry = y + i * ROW
        # Proportional widths keep differences in the reported scores honest.
        width = BAR_W * (score / peak)
        accent = svg.PURPLE if i == 0 else svg.CYAN if score >= peak * 0.1 else svg.COMMENT
        body.append(
            f'    <text x="{svg.PAD}" y="{ry + 5}" font-size="15" fill="{svg.FG}">'
            f'{svg.esc(name)}</text>'
            f'<rect x="{BAR_X}" y="{ry - 9}" width="{width:.1f}" height="14" rx="4" fill="{accent}"/>'
            f'<text x="{BAR_X + width + 12:.0f}" y="{ry + 4}" font-size="13" '
            f'fill="{svg.FG}">{score_label(score)}</text>'
        )

    y += len(shown) * ROW + 16
    body.append(svg.note("activity-based scores, not direct skill measurements · proportional bars", y))
    y += 22
    body.append(svg.note(f"retrieved {stamp} UTC · source codersrank.io · upstream updates separately", y))
    height = y + 30

    aria = f"CodersRank technology activity scores, fetched {stamp} UTC: " + ", ".join(
        f"{name} score {score_label(score)}" for name, score in shown
    )
    return svg.card(height, f"{LOGIN}@homelab: ~/detected", aria, "\n".join(body)), height


def main():
    rows = fetch()
    markup, height = build(rows)
    with open(OUT, "w", encoding="utf-8") as handle:
        handle.write(markup)
    print(f"wrote {OUT}\n  {len(rows)} technologies, showing {min(TOP_N, len(rows))}, height {height}px")


if __name__ == "__main__":
    main()
