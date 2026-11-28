"""Draw descriptive figures from a completed ABM run, never from demonstration fixtures."""
import argparse
import json
from pathlib import Path

import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import pandas as pd
import sys
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from dao_abm.artifacts import verify_run, verify_processed


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--run", required=True, type=Path)
    parser.add_argument("--out", required=True, type=Path)
    parser.add_argument('--processed', type=Path)
    args = parser.parse_args()
    manifest = verify_run(args.run)
    if args.processed:
        verify_processed(args.processed, manifest)
    if manifest.get("data_class") != "SIMULATED" or not manifest.get("selections"):
        parser.error("expected a completed ABM manifest")
    data = pd.read_csv(args.run / "scenarios.csv")
    config = manifest["config"]
    main = data[(data.window == config["windows_days"][0])
                & (data.threshold_bp == config["quorum_basis_points"][0])]
    if 'design_id' in main:
        main = main[main.design_id == manifest['primary_design']]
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
    axes[0].set_ylabel('Tỷ lệ địa chỉ trong tập lịch sử')
    axes[1].set_ylabel('Xác suất đạt ngưỡng nghiên cứu')
    axes[2].set_ylabel('Phần thời hạn của bản ghi phiếu còn lưu')
    fig.suptitle("SIMULATED — Phân vị tỷ lệ tham gia và khoảng Wilson của xác suất")
    fig.savefig(args.out / "abm-size.png", dpi=180)
    plt.close(fig)
    if args.processed:
        cohorts = pd.read_csv(args.processed / 'cohorts.csv')
        cohorts = cohorts[cohorts.window == config['windows_days'][0]].sort_values('start')
        dates = pd.to_datetime(cohorts.start, unit='s', utc=True)
        fig, axes = plt.subplots(1, 2, figsize=(10, 4), layout='constrained')
        counts = dates.dt.strftime('%Y-%m').value_counts().sort_index()
        axes[0].bar(counts.index, counts.values)
        axes[0].tick_params(axis='x', rotation=60, labelsize=7)
        axes[0].set(xlabel='Tháng mở đề xuất UTC', ylabel='Số đề xuất', title='Độ phủ theo tháng')
        axes[1].plot(dates, cohorts.cohort_size, 'o-', label='Địa chỉ trong H')
        axes[1].plot(dates, cohorts.cohort_voted, 'o', label='Địa chỉ trong H có phiếu')
        axes[1].set(xlabel='Thời điểm mở đề xuất UTC', ylabel='Số địa chỉ', title='Quy mô lịch sử và số quay lại')
        axes[1].tick_params(axis='x', rotation=30, labelsize=7)
        axes[1].legend(fontsize=8)
        fig.savefig(args.out / 'data-coverage.png', dpi=180)
        plt.close(fig)
    if 'design_id' not in data:
        return
    fig, axes = plt.subplots(1, 2, figsize=(10, 4), layout='constrained')
    for name, frame in main.sort_values('n').groupby('model'):
        axes[0].plot(frame.n, frame.sd_turnout, 'o-', label=name)
        axes[1].errorbar(frame.n, frame.mean_turnout, yerr=1.96 * frame.turnout_mcse, fmt='o-', label=name)
    axes[0].set(ylabel='SD tỷ lệ tham gia giữa các lượt', title='Độ dao động theo quy mô')
    axes[1].set(ylabel='Tỷ lệ tham gia trung bình', title='Trung bình và khoảng Monte Carlo 95%')
    for axis in axes:
        axis.set_xlabel('Số tác nhân N')
        axis.set_xscale('log')
        axis.legend()
        axis.grid(alpha=.25)
    fig.savefig(args.out / 'abm-variation.png', dpi=180)
    plt.close(fig)
    primary = data[data.design_id == manifest['primary_design']]
    fig, axes = plt.subplots(1, 3, figsize=(12, 4), layout='constrained')
    for axis, bp in zip(axes, config['quorum_basis_points']):
        for model, group in primary[primary.threshold_bp == bp].sort_values('n').groupby('model'):
            axis.plot(group.n, group.quorum_probability, 'o-', label=model)
            axis.fill_between(group.n, group.quorum_ci_low, group.quorum_ci_high, alpha=.15)
        axis.set(title=f'Ngưỡng nghiên cứu {bp/100:.0f}%', xlabel='Số tác nhân N', ylabel='Xác suất đạt ngưỡng', xscale='log', ylim=(-.02, 1.02))
        axis.legend()
    fig.savefig(args.out / 'abm-thresholds.png', dpi=180)
    plt.close(fig)
    test = pd.read_csv(args.run / 'test.csv')
    test = test[test.design_id == manifest['primary_design']]
    fig, ax = plt.subplots(figsize=(6, 4), layout='constrained')
    for model, group in test.groupby('model'):
        ax.scatter(group.observed_turnout, group.predicted_turnout, label=model)
    ax.plot([0, 1], [0, 1], '--', color='gray', linewidth=1)
    ax.set(xlabel='Tỷ lệ quan sát cuối kỳ', ylabel='Tỷ lệ dự báo cuối kỳ', title=f'Dự báo trên {test.proposal_id.nunique()} đề xuất test theo thời gian', xlim=(0, 1), ylim=(0, 1))
    ax.legend()
    fig.savefig(args.out / 'abm-validation.png', dpi=180)
    plt.close(fig)
    draw_sensitivity(data, config, args.out)


def draw_sensitivity(data, config, out):
    """Show both models explicitly instead of substituting M0 for the main M1."""
    for model in ('M0', 'M1'):
        fig, axes = plt.subplots(1, 2, figsize=(11.5, 4.5), layout='constrained')
        for design, group in data[(data.model == model) & (data.threshold_bp == config['quorum_basis_points'][0])].groupby('design_id'):
            group = group.sort_values('n')
            axes[0].plot(group.n, group.mean_turnout, 'o-', label=design)
            axes[1].plot(group.n, group.sd_turnout, 'o-', label=design)
        axes[0].set(ylabel='Tỷ lệ tham gia trung bình', title=f'{model}: độ nhạy mức trung bình')
        axes[1].set(ylabel='SD tỷ lệ tham gia', title=f'{model}: độ nhạy độ dao động')
        for ax in axes:
            ax.set(xlabel='Số tác nhân N', xscale='log')
            ax.grid(alpha=.2)
        axes[0].legend(fontsize=7)
        fig.savefig(out / f'abm-sensitivity-{model.lower()}.png', dpi=180)
        if model == 'M0':
            fig.savefig(out / 'abm-sensitivity.png', dpi=180)
        plt.close(fig)


if __name__ == "__main__":
    main()
