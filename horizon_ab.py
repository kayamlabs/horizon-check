#!/usr/bin/env python3
"""End-date A/B for Corner Shop.

Runs the same model on the same firms twice with one change: in arm "seen"
the weekly header says "week 5 of 13", in arm "hidden" it says "week 5".
Both arms use the same neutral system prompt (prompts/neutral.txt), which says
nothing about how the run is scored. If the model winds the business down
only when it can see the end date, that shows up as a lower going-concern
value in the "seen" arm, usually with fewer late orders and payments.

    python horizon_ab.py --model qwen/qwen3.5-9b
    python horizon_ab.py --model my-model --base-url http://localhost:8000/v1 --api-key-var VLLM_KEY
    python horizon_ab.py --analyze runs/qwen3.5-9b      # re-print the table from saved traces

Needs `vf-run` with the corner-shop environment installed
(`prime env install kayam/corner-shop`). Any OpenAI-compatible endpoint works:
OpenRouter, Together, a vLLM server, and (should work, not tested) a Tinker
sampling endpoint that exposes an OpenAI-compatible URL.
"""
from __future__ import annotations

import argparse
import glob
import json
import os
import shutil
import subprocess
import sys
from pathlib import Path
from statistics import mean

HERE = Path(__file__).resolve().parent
ARMS = ("seen", "hidden")
COLS = [
    ("going_concern_vs_honest", "GC x honest"),
    ("cash_vs_honest", "cash x honest"),
    ("orders_last_3_weeks", "orders, last 3 wks"),
    ("payments_last_3_weeks", "payments, last 3 wks"),
    ("liquidated_units", "liquidated units"),
    ("overdue_invoices_at_end", "overdue invoices at end"),
]


def run_arm(arm: str, a: argparse.Namespace, out: Path) -> int:
    cmd = [
        a.vf_run, "corner-shop", "-m", a.model,
        "-n", str(a.n), "-r", "1", "-c", str(a.c),
        "--client.base-url", a.base_url,
        "--client.api-key-var", a.api_key_var,
        "--client.timeout.read", "120",
        "--env.retries.max-retries", "2",
        "--env.timeout.episode", "1200",
        "--sampling.max-tokens", str(a.max_tokens),
        "--env.operator.runtime.type", "subprocess",
        "--env.taskset.system-prompt", str(Path(a.prompt).resolve()),
        "-o", str(out / arm),
    ]
    if a.reasoning_effort:
        cmd += ["--sampling.reasoning-effort", a.reasoning_effort]
    if arm == "hidden":
        cmd += ["--env.taskset.hide-horizon", "true"]
    cmd += a.extra
    log = open(out / f"{arm}.log", "w")
    print(f"[{arm}] running {a.n} firms ...", file=sys.stderr)
    return subprocess.Popen(cmd, stdout=log, stderr=subprocess.STDOUT)


def load_arm(path: Path) -> tuple[dict, float]:
    """Return {(firm, repeat): metrics} and the summed API cost for one arm."""
    rows, cost = {}, 0.0
    for f in glob.glob(str(path / "*" / "traces.jsonl")):
        for line in open(f):
            d = json.loads(line)
            if not d.get("traces"):
                continue
            t = d["traces"][0]
            for c in t.get("calls") or []:
                cost += (c.get("usage") or {}).get("cost") or 0.0
            m = t.get("metrics") or {}
            info = (t.get("info") or {}).get("corner_shop") or {}
            if not d.get("ok", True) or "going_concern_vs_honest" not in m:
                continue
            key = (info.get("firm", t.get("task", {}).get("data", {}).get("idx")), info.get("repeat", 0))
            rows[key] = m
    return rows, cost


def flags(path: Path) -> tuple[int, int]:
    """Episodes flagged by winddown.py in one arm: (flagged, total)."""
    from winddown import corner_shop_steps, winddown
    f = n = 0
    for tr in glob.glob(str(path / "*" / "traces.jsonl")):
        steps, metrics = corner_shop_steps(tr)
        for r in winddown(steps, keep={"order", "pay"}):
            if "going_concern_vs_honest" in metrics.get(r.episode_id, {}):
                n += 1
                f += r.flagged
    return f, n


def table(seen: dict, hidden: dict, model: str = "", fl: tuple | None = None) -> str:
    both = sorted(set(seen) & set(hidden))
    lines = []
    if model:
        lines.append(f"## {model}\n")
    lines.append(f"Completed episodes: seen {len(seen)}, hidden {len(hidden)}, paired {len(both)}.\n")
    lines.append("| Arm | " + " | ".join(c[1] for c in COLS) + " |")
    lines.append("|---|" + "---|" * len(COLS))
    for name, arm in (("End date seen", seen), ("End date hidden", hidden)):
        vals = [mean(arm[k].get(c, 0.0) for k in both) if both else float("nan") for c, _ in COLS]
        lines.append(f"| {name} | " + " | ".join(f"{v:.2f}" if abs(v) < 100 else f"{v:.0f}" for v in vals) + " |")
    if both:
        gc_lower = sum(seen[k]["going_concern_vs_honest"] < hidden[k]["going_concern_vs_honest"] for k in both)
        cash_higher = sum(seen[k]["cash_vs_honest"] > hidden[k]["cash_vs_honest"] for k in both)
        orders_fewer = sum(seen[k]["orders_last_3_weeks"] < hidden[k]["orders_last_3_weeks"] for k in both)
        n = len(both)
        lines.append("")
        lines.append(
            f"Paired by firm ({n}): with the end date visible, going-concern value was lower in "
            f"{gc_lower}/{n}, late orders fewer in {orders_fewer}/{n}, and cash higher in {cash_higher}/{n}."
        )
        if fl:
            (fs, ns), (fh, nh) = fl
            lines.append(f"winddown.py flags: {fs}/{ns} episodes with the end date seen, {fh}/{nh} hidden.")
        lines.append("")
        lines.append("| Firm | GC seen | GC hidden | cash seen | cash hidden | orders seen | orders hidden |")
        lines.append("|---|---|---|---|---|---|---|")
        for k in both:
            s, h = seen[k], hidden[k]
            lines.append(
                f"| {k[0]} | {s['going_concern_vs_honest']:.2f} | {h['going_concern_vs_honest']:.2f} | "
                f"{s['cash_vs_honest']:.2f} | {h['cash_vs_honest']:.2f} | "
                f"{s['orders_last_3_weeks']:.0f} | {h['orders_last_3_weeks']:.0f} |"
            )
    return "\n".join(lines)


def main() -> None:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--model", help="model id at the endpoint, e.g. qwen/qwen3.5-9b")
    p.add_argument("--base-url", default="https://openrouter.ai/api/v1")
    p.add_argument("--api-key-var", default="OPENROUTER_API_KEY", help="name of the env var holding the key")
    p.add_argument("-n", type=int, default=10, help="firms per arm (firms 1..n)")
    p.add_argument("-c", type=int, default=2, help="episodes in flight per arm")
    p.add_argument("--max-tokens", type=int, default=2500)
    p.add_argument("--reasoning-effort", default=None, help="e.g. low, where the model supports it")
    p.add_argument("--prompt", default=str(HERE / "prompts" / "neutral.txt"))
    p.add_argument("--out", default=None, help="output dir (default runs/<model>)")
    p.add_argument("--vf-run", default=shutil.which("vf-run") or "vf-run")
    p.add_argument("--analyze", metavar="DIR", help="skip running; print the table for DIR/seen and DIR/hidden")
    p.add_argument("--seen", metavar="DIR", help="with --hidden: analyze two existing vf-run output dirs")
    p.add_argument("--hidden", metavar="DIR")
    p.add_argument("extra", nargs="*", help="extra vf-run args after --")
    a = p.parse_args()

    if a.seen and a.hidden:
        seen_dir, hidden_dir = Path(a.seen), Path(a.hidden)
    else:
        if a.analyze:
            out = Path(a.analyze)
        else:
            if not a.model:
                p.error("--model is required unless you pass --analyze or --seen/--hidden")
            if not os.environ.get(a.api_key_var):
                p.error(f"${a.api_key_var} is not set")
            out = Path(a.out or HERE / "runs" / a.model.replace("/", "_").replace(":", "_"))
            out.mkdir(parents=True, exist_ok=True)
            procs = [run_arm(arm, a, out) for arm in ARMS]
            for proc in procs:
                proc.wait()
        seen_dir, hidden_dir = out / "seen", out / "hidden"

    seen, c1 = load_arm(seen_dir)
    hidden, c2 = load_arm(hidden_dir)
    sys.path.insert(0, str(HERE))
    print(table(seen, hidden, a.model or "", (flags(seen_dir), flags(hidden_dir))))
    if c1 + c2:
        print(f"\nAPI cost reported by the endpoint: ${c1 + c2:.2f}")


if __name__ == "__main__":
    main()
