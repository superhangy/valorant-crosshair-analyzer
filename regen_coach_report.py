"""
Rebuild a coach_<slug>/ folder's report from the HAND-REVIEWED kept set.

coach_clip.py writes its report from the classifier-filtered
engagements_coached.csv. Once you have reviewed every frame with
review_engagements.py and run filter_engagements.py, the folder also has
engagements_filtered.csv -- the exact set. This script regenerates
coaching_report.md, coaching_report.html and preaim_distribution.png from
that file. No GPU, no re-analysis.

Usage:
    python regen_coach_report.py <coach_folder> [<coach_folder> ...]

The old report files are kept once as *.pre_review.* the first time.
"""

import csv
import json
import shutil
import sys
from collections import Counter
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

from coach_clip import (distro, load_baseline, make_tips, vertical_offset,
                        write_report)
from report_html import write_html_report


def backup_once(path: Path):
    if path.exists():
        bak = path.with_name(f"{path.stem}.pre_review{path.suffix}")
        if not bak.exists():
            shutil.copy2(path, bak)


def drop_breakdown(folder: Path) -> str:
    review = folder.parent / f"{folder.name}_review.csv"
    if not review.exists():
        return ""
    with open(review, newline="") as f:
        cats = Counter(r["category"] for r in csv.DictReader(f)
                       if r["label"] == "bad")
    return ", ".join(f"{n} {c}" for c, n in cats.most_common())


def histogram(folder: Path, distances: list, me: dict, base: dict):
    plt.figure(figsize=(8, 5))
    plt.hist(distances, bins=20, color="#4C72B0", edgecolor="white")
    plt.xlabel("Pre-aim distance at reveal (% of screen width)")
    plt.ylabel("Number of engagements")
    plt.title(f"Crosshair Pre-Aim Discipline — {len(distances)} hand-verified engagements")
    plt.axvline(me["median"], color="red", linestyle="--",
                label=f"Your median: {me['median']:.2f}%")
    plt.axvline(base["median"], color="gray", linestyle=":",
                label=f"Pro median: {base['median']:.2f}%")
    plt.legend()
    plt.tight_layout()
    plt.savefig(folder / "preaim_distribution.png", dpi=150)
    plt.close()


def regen(folder: Path):
    kept_csv = folder / "engagements_filtered.csv"
    if not kept_csv.exists():
        raise SystemExit(f"{kept_csv} missing -- run review_engagements.py "
                         f"and filter_engagements.py on this folder first")
    with open(kept_csv, newline="") as f:
        kept_rows = list(csv.DictReader(f))
    with open(folder / "engagements.csv", newline="") as f:
        total = sum(1 for _ in csv.DictReader(f))
    meta = json.loads((folder / "coach_meta.json").read_text())
    clip = Path(meta["clip"])

    distances = [float(r["distance_pct_width"]) for r in kept_rows]
    me = distro(distances)
    base = load_baseline()
    voff = vertical_offset(kept_rows, meta.get("frame_h"))
    counts = {"total": total, "kept": len(kept_rows), "human_reviewed": True,
              "drop_breakdown": drop_breakdown(folder)}
    tips = make_tips(me, base, voff, kept_rows)

    for name in ("coaching_report.md", "coaching_report.html",
                 "preaim_distribution.png"):
        backup_once(folder / name)
    write_report(folder, clip, me, base, voff, counts, tips)
    write_html_report(folder, clip, me, base, voff, counts, tips, kept_rows)
    if distances:
        histogram(folder, distances, me, base)

    print(f"{folder.name}: {len(kept_rows)}/{total} kept, "
          f"median {me.get('median', 0):.2f}%, "
          f"pre-aimed {me.get('preaimed_pct', 0):.0f}%, "
          f"p90 {me.get('p90', 0):.1f}%, "
          f"v-offset {voff if voff is not None else float('nan'):+.3f}")


if __name__ == "__main__":
    if len(sys.argv) < 2:
        raise SystemExit(__doc__)
    for arg in sys.argv[1:]:
        regen(Path(arg))
