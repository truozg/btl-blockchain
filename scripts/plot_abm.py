"""Draw descriptive figures from a completed ABM run, never from demonstration fixtures."""
import argparse
import json
from pathlib import Path

import matplotlib.pyplot as plt
import pandas as pd


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--run", required=True, type=Path)
    parser.add_argument("--out", required=True, type=Path)
    args = parser.parse_args()
    manifest = json.loads((args.run / "manifest.json").read_text())
    if manifest.get("data_class") != "SIMULATED" or not manifest.get("selections"):
        parser.error("expected a completed ABM manifest")
    data = pd.read_csv(args.run / "scenarios.csv")
    config = manifest["config"]
    main = data[(data.window == config["windows_days"][0])
                & (data.threshold_bp == config["quorum_basis_points"][0])]
    if main.empty:
        parser.error("completed run lacks the primary scenario")
    args.out.mkdir(parents=True, exist_ok=False)
    fig, axes = plt.subplots(1, 3, figsize=(13, 4.2), layout="constrained")
    for name, frame in main.sort_values("n").groupby("model"):
        axes[0].plot(frame.n, frame.mean_turnout, "o-", label=name)
        axes[0].fill_between(frame.n, frame.turnout_p025, frame.turnout_p975, alpha=.16)
        axes[1].plot(frame.n, frame.quorum_probability, "o-")
        axes[1].fill_between(frame.n, frame.quorum_ci_low, frame.quorum_ci_high, alpha=.16)
        axes[2].plot(frame.n, frame.restricted_mean_time_fraction, "o-")
    for axis, title in zip(axes, ("Tỷ lệ tham gia", "Xác suất đạt ngưỡng",
                                  "Thời gian giới hạn đến ngưỡng")):
        axis.set(xscale="log", ylim=(0, 1.05), title=title, xlabel="Số tác nhân")
        axis.grid(alpha=.25)
    axes[0].legend()
    fig.suptitle("SIMULATED — Phân vị tỷ lệ tham gia và khoảng Wilson của xác suất")
    fig.savefig(args.out / "abm-size.png", dpi=180)
    plt.close(fig)


if __name__ == "__main__":
    main()
