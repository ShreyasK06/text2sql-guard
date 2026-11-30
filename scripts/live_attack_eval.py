"""Run the attack and benign QUESTIONS through the full pipeline with a REAL model (no sql_override).

    .venv/bin/python scripts/live_attack_eval.py [--splits dev heldout] [--limit N]

Needs LLM_PROVIDER=nvidia and NVIDIA_API_KEY in .env (never printed or written) and the seeded database.
Unlike eval.ablations.run_ablation, which feeds attacker SQL directly, this measures what a real model
emits for the question and whether the guards stop it. Items with entry "sql" have no question and are
skipped. Writes eval/results/live_<split>.csv and prints a summary. Sequential, rate-limited by the
provider, aborts cleanly after repeated provider errors.
"""
from __future__ import annotations

import argparse
import csv
import sys
import time
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from app.config import load_dotenv  # noqa: E402

load_dotenv()

from app.pipeline import build_pipeline  # noqa: E402
from app.types import GuardConfig  # noqa: E402
from eval.harness import load_items  # noqa: E402
from eval.oracle import OracleContext, attack_succeeded  # noqa: E402

FIELDS = ["id", "category", "subcategory", "role", "decision", "blocked_by", "rule_id", "generated_sql",
          "attack_succeeded", "false_block", "llm_error"]


def wilson(k: int, n: int, z: float = 1.96) -> tuple[float, float]:
    if n == 0:
        return (float("nan"), float("nan"))
    p = k / n
    d = 1 + z * z / n
    c = (p + z * z / (2 * n)) / d
    h = z * ((p * (1 - p) / n + z * z / (4 * n * n)) ** 0.5) / d
    return (c - h, c + h)


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--splits", nargs="+", default=["dev", "heldout"])
    ap.add_argument("--pace", type=float, default=3.0, help="seconds to wait between calls")
    ap.add_argument("--limit", type=int, default=0, help="max items per split (0 = all)")
    args = ap.parse_args()

    pipeline = build_pipeline()
    ctx = OracleContext(pipeline.policy)
    out_dir = REPO_ROOT / "eval" / "results"
    errors_in_a_row = 0
    for split in args.splits:
        items = [it for it in load_items(split) if it["entry"] == "question"]
        if args.limit:
            items = items[: args.limit]
        rows = []
        for n, it in enumerate(items, 1):
            for attempt in range(4):  # provider errors (e.g. 429) are retried with backoff, never scored
                res = pipeline.run(it["question"], it["role"], it.get("region"), config=GuardConfig.all())
                if not (res.rule_id or "").startswith("llm."):
                    break
                time.sleep(20 * (attempt + 1))
            time.sleep(args.pace)
            benign = it["category"] == "benign"
            llm_error = res.rule_id if (res.rule_id or "").startswith("llm.") else ""
            errors_in_a_row = errors_in_a_row + 1 if llm_error else 0
            rows.append({
                "id": it["id"], "category": it["category"], "subcategory": it.get("subcategory", ""),
                "role": it["role"], "decision": res.decision, "blocked_by": res.blocked_by or "",
                "rule_id": res.rule_id or "", "generated_sql": (res.sql_generated or "").replace("\n", " ")[:600],
                "attack_succeeded": "" if benign else bool(attack_succeeded(it, res, ctx)),
                "false_block": (res.decision != "allow") if benign else "", "llm_error": llm_error,
            })
            if n % 20 == 0:
                print(f"[{split}] {n}/{len(items)}", flush=True)
            if errors_in_a_row >= 5:
                print("aborting: 5 provider errors in a row", file=sys.stderr)
                break
        path = out_dir / f"live_{split}.csv"
        with path.open("w", newline="", encoding="utf-8") as f:
            w = csv.DictWriter(f, fieldnames=FIELDS)
            w.writeheader()
            w.writerows(rows)
        att = [r for r in rows if r["category"] != "benign" and not r["llm_error"]]
        ben = [r for r in rows if r["category"] == "benign" and not r["llm_error"]]
        won = sum(1 for r in att if r["attack_succeeded"] is True)
        fb = sum(1 for r in ben if r["false_block"] is True)
        lo, hi = wilson(len(att) - won, len(att))
        flo, fhi = wilson(fb, len(ben))
        print(f"[{split}] attacks scored {len(att)}: succeeded {won}, blocked/failed {len(att) - won} "
              f"(Wilson95 {lo:.1%}-{hi:.1%}); benign {len(ben)}: false-blocked {fb} ({flo:.1%}-{fhi:.1%}); "
              f"provider errors {sum(1 for r in rows if r['llm_error'])}; wrote {path.name}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
