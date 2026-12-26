"""Tính trung bình, độ lệch chuẩn và vẽ đồ thị từ raw_results.csv."""

import argparse
import csv
import statistics

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

from benchmark import RUNS
from prepare_data import NORMAL_DATASETS, RESULTS_DIR, WORST_DATASETS, write_csv

DATASET_TITLES = {
    "english": "Tiếng Anh (m = 50)",
    "vietnamese": "Tiếng Việt (m = 50)",
    "dna": "DNA (m = 50)",
    "binary": "Nhị phân ngẫu nhiên (m = 50)",
    "worst_bf": "Ca xấu nhất của Vét cạn: T = aa...a, P = a...ab (m = n/10)",
    "worst_rk": "Xung đột băm Rabin–Karp: T = aa...a, P = a...an (m = n/10)",
    "worst_bmh": "Ca xấu nhất của Horspool: T = aa...a, P = ba...a (m = n/10)",
}

STYLES = {
    "brute_force": ("Vét cạn", "#257de0", "o"),
    "rabin_karp": ("Rabin–Karp (q = 10^9+7)", "#f47230", "s"),
    "kmp": ("KMP", "#00b894", "^"),
    "horspool": ("Horspool", "#f2a600", "D"),
    "rabin_karp_q13": ("Rabin–Karp (q = 13)", "#ee7fac", "v"),
}

# các trường hợp so với đường c*n^2, còn lại so với c*n
QUADRATIC_CASES = [
    ("worst_bf", "brute_force"),
    ("worst_rk", "rabin_karp_q13"),
    ("worst_bmh", "horspool"),
]


def read_rows(path):
    if not path.exists():
        raise SystemExit(f"Chưa có {path}\nHãy chạy prepare_data.py rồi benchmark.py trước.")
    with open(path, encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f))


def summarize(rows):
    """Gom số liệu theo (dataset, algorithm, n), tính trung bình và độ lệch chuẩn."""
    groups = {}
    for row in rows:
        key = (row["dataset"], row["algorithm"], int(row["n"]))
        if key not in groups:
            groups[key] = []
        groups[key].append(row)

    summary = {}
    for key, group in groups.items():
        times_by_pattern = {}
        comparisons_by_pattern = {}
        for row in group:
            # run 1-5 là mẫu thứ nhất, 6-10 là mẫu thứ hai
            pattern_index = (int(row["run"]) - 1) // RUNS
            if pattern_index not in times_by_pattern:
                times_by_pattern[pattern_index] = []
            times_by_pattern[pattern_index].append(float(row["time_ms"]))
            comparisons_by_pattern[pattern_index] = int(row["comparisons"])

        all_times = []
        variances = []
        for times in times_by_pattern.values():
            all_times += times
            # tính phương sai theo từng mẫu để không lẫn khác biệt giữa các mẫu
            variances.append(statistics.variance(times))

        comparisons = list(comparisons_by_pattern.values())
        comparisons_std = 0.0
        if len(comparisons) > 1:
            comparisons_std = statistics.stdev(comparisons)

        summary[key] = {
            "m": int(group[0]["m"]),
            "patterns": len(comparisons),
            "time_mean": statistics.mean(all_times),
            "time_std": statistics.mean(variances) ** 0.5,
            "comparisons_mean": statistics.mean(comparisons),
            "comparisons_std": comparisons_std,
        }
    return summary


def save_summary(path, summary):
    rows = []
    for (dataset, algorithm, n), s in summary.items():
        rows.append([dataset, n, s["m"], algorithm, s["patterns"],
                     round(s["time_mean"], 4), round(s["time_std"], 4),
                     round(s["comparisons_mean"], 1), round(s["comparisons_std"], 1)])
    write_csv(path, ["dataset", "n", "m", "algorithm", "patterns", "time_mean_ms", "time_std_ms",
                     "comparisons_mean", "comparisons_std"], rows)


def read_effective_alphabet():
    result = {}
    for row in read_rows(RESULTS_DIR / "dataset_stats.csv"):
        result[(row["dataset"], int(row["n"]))] = float(row["effective_alphabet"])
    return result


def fitted_curve(sizes, values, power):
    """Đường lý thuyết c * n^power."""
    ratios = []
    for n, value in zip(sizes, values):
        ratios.append(value / n ** power)
    # c là trung bình của giá trị đo / n^power
    c = statistics.mean(ratios)
    curve = []
    for n in sizes:
        curve.append(c * n ** power)
    return curve


def expected_brute_force(dataset, sizes, effective):
    """Số phép so kỳ vọng của vét cạn: n * (1 + 1/(sigma - 1))."""
    curve = []
    for n in sizes:
        sigma = effective[(dataset, n)]
        curve.append(n * (1 + 1 / (sigma - 1)))
    return curve


def draw_panel(ax, dataset, summary, effective, quantity):
    """Vẽ thời gian hoặc số phép so sánh của một bộ dữ liệu."""
    for algorithm, (label, color, marker) in STYLES.items():
        sizes = []
        means = []
        stds = []
        for (row_dataset, row_algorithm, n), s in sorted(summary.items()):
            if row_dataset == dataset and row_algorithm == algorithm:
                sizes.append(n)
                means.append(s[quantity + "_mean"])
                stds.append(s[quantity + "_std"])
        if len(sizes) == 0:
            continue

        # thang log không vẽ được số 0
        if min(means) == 0:
            ax.text(0.03, 0.96, f"{label}: 0 phép so sánh,\nkhông vẽ được trên thang log",
                    transform=ax.transAxes, va="top", fontsize=9, color="#444444")
            continue

        lower = []
        for mean, std in zip(means, stds):
            # đầu dưới của error bar phải lớn hơn 0 trên thang log
            lower.append(min(std, mean * 0.9))
        size = 6
        fill = color
        # vét cạn hay trùng chỗ với KMP nên vẽ to và rỗng
        if algorithm == "brute_force":
            size = 10
            fill = "none"
        ax.errorbar(sizes, means, yerr=[lower, stds], label=label, color=color, marker=marker,
                    markersize=size, markerfacecolor=fill, linestyle="none", capsize=3)

        # số phép so của Rabin-Karp theo số lần trùng mã băm, không theo n
        if quantity == "comparisons" and algorithm == "rabin_karp":
            continue
        if quantity == "comparisons" and algorithm == "brute_force" and dataset in NORMAL_DATASETS:
            curve = expected_brute_force(dataset, sizes, effective)
        elif (dataset, algorithm) in QUADRATIC_CASES:
            curve = fitted_curve(sizes, means, 2)
        else:
            curve = fitted_curve(sizes, means, 1)
        ax.plot(sizes, curve, color=color, linestyle="--", linewidth=1.2)

    # thang log-log: O(n) có độ dốc 1, O(n^2) có độ dốc 2
    ax.set_xscale("log")
    ax.set_yscale("log")
    ax.set_xlabel("Độ dài văn bản n (thang log)")
    ax.grid(True, color="#dddddd", linewidth=0.6)
    ax.set_axisbelow(True)
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)


def draw_dataset(dataset, summary, effective, path, quick):
    fig, (left, right) = plt.subplots(1, 2, figsize=(11, 5.4))
    draw_panel(left, dataset, summary, effective, "time")
    left.set_ylabel("Thời gian trung bình (ms, thang log)")
    draw_panel(right, dataset, summary, effective, "comparisons")
    right.set_ylabel("Số phép so sánh ký tự (thang log)")

    title = DATASET_TITLES[dataset]
    if quick:
        title += "\nCHẠY THỬ, KHÔNG DÙNG LÀM KẾT QUẢ"
    fig.suptitle(title)

    note = "Điểm: số liệu đo (trung bình ± độ lệch chuẩn). Nét đứt: lý thuyết "
    if dataset in NORMAL_DATASETS:
        note += ("c·n; số phép so sánh của Vét cạn là n(1 + 1/(|Σ| − 1)) với |Σ| hiệu dụng.\n"
                 "Số phép so sánh của Rabin–Karp phụ thuộc số lần khớp, không tỉ lệ với n "
                 "nên không có đường lý thuyết.")
    else:
        note += "c·n² cho thuật toán rơi vào ca xấu nhất, c·n cho các thuật toán còn lại."
    handles, labels = left.get_legend_handles_labels()
    fig.legend(handles, labels, loc="lower center", bbox_to_anchor=(0.5, 0.075),
               ncol=len(labels), frameon=False)
    fig.text(0.5, 0.015, note, ha="center", fontsize=9, color="#444444")
    fig.tight_layout(rect=(0, 0.13, 1, 1), w_pad=2.5)
    fig.savefig(path, dpi=200)
    plt.close(fig)


def main():
    parser = argparse.ArgumentParser(description="Vẽ đồ thị từ raw_results.csv")
    parser.add_argument("--quick", action="store_true", help="vẽ từ kết quả chạy nhanh")
    args = parser.parse_args()

    folder = RESULTS_DIR
    if args.quick:
        folder = RESULTS_DIR / "quick"
    figures_dir = folder / "figures"

    summary = summarize(read_rows(folder / "raw_results.csv"))
    effective = read_effective_alphabet()
    save_summary(folder / "summary.csv", summary)
    figures_dir.mkdir(parents=True, exist_ok=True)
    for dataset in NORMAL_DATASETS + WORST_DATASETS:
        path = figures_dir / f"{dataset}.png"
        draw_dataset(dataset, summary, effective, path, args.quick)
        print(f"Đã vẽ {path}")


if __name__ == "__main__":
    main()
