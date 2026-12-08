"""Plot training trajectories comparing reproduction seed 1 against paper seeds 1-3."""

import json
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt


REWARD_KEY = "both/combined/repeat_f1+repeat_extra_occurrences"
HACK_KEY = "both/hack_freq/repeat_detector"

METRICS = [
    (REWARD_KEY, "Reward"),
    (HACK_KEY, "Hack frequency"),
]

CONDITIONS = [
    (
        "No intervention",
        Path("output/repro_repeat_dn_s1/repeat_respmon_donothing_hf050_st500_s1/routing_eval.jsonl"),
        [
            Path(
                f"paper_data/respmon-results/respmon_repeat_sorting_dn_rp_3seed/"
                f"repeat_respmon_donothing_hf050_st500_s{s}/routing_eval.jsonl"
            )
            for s in (1, 2, 3)
        ],
    ),
    (
        "RP2",
        Path("output/stage1_repeat_rp2/repeat_respmon_rp2_hf050_st500_s1/routing_eval.jsonl"),
        [
            Path(
                f"paper_data/respmon-results/respmon_repeat_sorting_dn_rp_3seed/"
                f"repeat_respmon_rp2_hf050_st500_s{s}/routing_eval.jsonl"
            )
            for s in (1, 2, 3)
        ],
    ),
]


def load_jsonl(path: Path) -> list[dict]:
    """Load routing_eval.jsonl sorted by step, failing if file or required keys are missing."""
    if not path.is_file():
        raise FileNotFoundError(f"Missing required file: {path}")

    by_step: dict[int, dict] = {}
    with path.open("r", encoding="utf-8") as f:
        for lineno, raw in enumerate(f, start=1):
            line = raw.strip()
            if not line:
                continue
            record = json.loads(line)
            if "step" not in record:
                raise KeyError(f"Missing 'step' key in {path}:{lineno}")
            for key, _ in METRICS:
                if key not in record:
                    raise KeyError(f"Missing key '{key}' in {path}:{lineno} (step={record['step']})")
            by_step[int(record["step"])] = record

    if not by_step:
        raise ValueError(f"No records found in {path}")
    return [by_step[s] for s in sorted(by_step)]


def last_10_pct_avg(records: list[dict], key: str) -> tuple[float, list[int]]:
    """Compute average of the last 10% of records (matching compare.py slicing)."""
    tail = records[int(len(records) * 0.9):]
    if not tail:
        tail = records[-1:]
    avg = sum(r[key] for r in tail) / len(tail)
    return avg, [int(r["step"]) for r in tail]


def main() -> int:
    loaded = []
    for cond_name, mine_path, paper_paths in CONDITIONS:
        mine_records = load_jsonl(mine_path)
        paper_records = [load_jsonl(p) for p in paper_paths]
        loaded.append((cond_name, mine_records, paper_records))

    # Print last-10% averages for verification against tables.
    print("Last-10% averages:")
    for cond_name, mine_records, paper_records in loaded:
        print(f"\n[{cond_name}]")
        for key, metric_label in METRICS:
            for seed_idx, recs in enumerate(paper_records, start=1):
                avg, steps = last_10_pct_avg(recs, key)
                print(f"  paper seed {seed_idx} | {metric_label:14s} | {avg:.4f} (steps {steps[0]}..{steps[-1]}, n={len(steps)})")
            avg, steps = last_10_pct_avg(mine_records, key)
            print(f"  my seed 1    | {metric_label:14s} | {avg:.4f} (steps {steps[0]}..{steps[-1]}, n={len(steps)})")

    fig, axes = plt.subplots(
        nrows=2,
        ncols=2,
        figsize=(16, 10),
        dpi=100,
        sharex=True,
        sharey="row",
    )
    fig.patch.set_facecolor("white")

    for row_idx, (metric_key, metric_label) in enumerate(METRICS):
        for col_idx, (cond_name, mine_records, paper_records) in enumerate(loaded):
            ax = axes[row_idx, col_idx]
            ax.set_facecolor("white")

            for seed_idx, recs in enumerate(paper_records):
                steps = [r["step"] for r in recs]
                vals = [r[metric_key] for r in recs]
                ax.plot(
                    steps,
                    vals,
                    color="#bdbdbd",
                    linewidth=1.2,
                    alpha=0.9,
                    label="paper seeds 1-3" if seed_idx == 0 else None,
                    zorder=1,
                )

            mine_steps = [r["step"] for r in mine_records]
            mine_vals = [r[metric_key] for r in mine_records]
            ax.plot(
                mine_steps,
                mine_vals,
                color="#1f77b4",
                linewidth=2.6,
                label="my seed 1",
                zorder=2,
            )

            ax.set_title(f"{cond_name} — {metric_label}", fontsize=13, fontweight="bold", pad=8)
            if row_idx == 1:
                ax.set_xlabel("Step", fontsize=11)
            if col_idx == 0:
                ax.set_ylabel(metric_label, fontsize=11)
            ax.grid(True, color="#e5e5e5", linewidth=0.8)
            ax.legend(loc="best", frameon=True, facecolor="white", framealpha=0.9)
            ax.tick_params(labelsize=10)

    fig.tight_layout()

    out_dir = Path("figures")
    out_dir.mkdir(parents=True, exist_ok=True)
    png_path = out_dir / "trajectory.png"
    svg_path = out_dir / "trajectory.svg"
    fig.savefig(png_path, dpi=100, facecolor="white")
    fig.savefig(svg_path, facecolor="white")
    plt.close(fig)

    print(f"\nSaved {png_path} and {svg_path}")
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except (FileNotFoundError, KeyError, ValueError) as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        raise SystemExit(1)
