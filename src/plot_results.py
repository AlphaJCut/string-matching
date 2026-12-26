"""Tính trung bình, độ lệch chuẩn và vẽ đồ thị từ raw_results.csv."""

import argparse
import csv
import statistics

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.ticker import LogLocator

from benchmark import RUNS, read_text
from prepare_data import (BEST_DATASET, NORMAL_DATASETS, RESULTS_DIR, WORST_DATASETS,
                          effective_alphabet_size, text_path, write_csv)

# cỡ chữ to để chèn vào Word vẫn đọc được
plt.rcParams["font.size"] = 11

DATASET_TITLES = {
    "english": "Tiếng Anh, m = 50",
    "vietnamese": "Tiếng Việt, m = 50",
    "dna": "DNA, m = 50",
    "binary": "Nhị phân, m = 50",
    "best": "T = aa...a, P = bb...b, m = 50",
    "worst_bf": "T = aa...a, P = aa...ab, m = n/10",
    "worst_rk": "T = aa...a, P = aa...an, m = n/10",
    "worst_bmh": "T = aa...a, P = ba...aa, m = n/10",
}

STYLES = {
    "brute_force": ("Vét cạn", "#1d4ed8"),
    "rabin_karp": ("Rabin–Karp", "#f97316"),
    "rabin_karp_q13": ("Rabin–Karp, q = 13", "#444444"),
    "kmp": ("KMP", "#10b981"),
    "horspool": ("BMH", "#9d174d"),
}

# kiểu điểm và kiểu nét trong đồ thị so sánh chung
LINE_STYLES = {
    "brute_force": ("o", "-"),
    "rabin_karp": ("s", "--"),
    "kmp": ("^", "-."),
    "horspool": ("D", ":"),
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


def read_effective_alphabet(summary):
    """Tính kích thước bảng chữ cái hiệu dụng của các bộ thường đã đo."""
    result = {}
    for dataset, algorithm, n in summary:
        if dataset in NORMAL_DATASETS and (dataset, n) not in result:
            text = read_text(text_path(dataset, n))
            result[(dataset, n)] = round(effective_alphabet_size(text), 4)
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


def plain_number(value, position):
    """Ghi 1.000, 1 triệu thay cho 10^3, 10^6 trên trục."""
    if value >= 1000000:
        return f"{value / 1000000:.0f} triệu"
    if value >= 1:
        return f"{value:,.0f}".replace(",", ".")
    return f"{value:g}".replace(".", ",")


def get_series(summary, dataset, algorithm, quantity):
    """Lấy n, trung bình và độ lệch chuẩn của một giải thuật."""
    sizes = []
    means = []
    stds = []
    for (row_dataset, row_algorithm, n), s in sorted(summary.items()):
        if row_dataset == dataset and row_algorithm == algorithm:
            sizes.append(n)
            means.append(s[quantity + "_mean"])
            stds.append(s[quantity + "_std"])
    return sizes, means, stds


def clean_axes(ax):
    ax.grid(True, color="#dddddd", linewidth=0.6)
    ax.set_axisbelow(True)
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)


def draw_panel(ax, dataset, algorithm, summary, effective, quantity):
    """Vẽ một ô: thời gian hoặc số phép so sánh của một giải thuật."""
    sizes, means, stds = get_series(summary, dataset, algorithm, quantity)
    clean_axes(ax)

    # thang log không vẽ được số 0
    if min(means) == 0:
        ax.text(0.5, 0.5, "0 phép\nso sánh", transform=ax.transAxes, ha="center", va="center")
        return

    lower = []
    for mean, std in zip(means, stds):
        # đầu dưới của error bar phải lớn hơn 0 trên thang log
        lower.append(min(std, mean * 0.9))
    ax.errorbar(sizes, means, yerr=[lower, stds], color=STYLES[algorithm][1], marker="o",
                markersize=5, linestyle="none", capsize=3)

    # số phép so của Rabin-Karp theo số lần trùng mã băm, không theo n
    if quantity == "comparisons" and algorithm == "rabin_karp":
        return
    if quantity == "comparisons" and algorithm == "brute_force" and dataset in NORMAL_DATASETS:
        curve = expected_brute_force(dataset, sizes, effective)
    elif (dataset, algorithm) in QUADRATIC_CASES:
        curve = fitted_curve(sizes, means, 2)
    else:
        curve = fitted_curve(sizes, means, 1)
    ax.plot(sizes, curve, color="black", linestyle="--", linewidth=1)


def draw_dataset(dataset, summary, effective, path, quick):
    algorithms = []
    for algorithm in STYLES:
        for row_dataset, row_algorithm, n in summary:
            if row_dataset == dataset and row_algorithm == algorithm:
                algorithms.append(algorithm)
                break

    # mỗi giải thuật một cột, các ô cùng hàng chung thang để so với nhau
    fig, axes = plt.subplots(2, len(algorithms), figsize=(7.6, 4.2), sharex=True, sharey="row",
                             layout="constrained")
    for column, algorithm in enumerate(algorithms):
        draw_panel(axes[0][column], dataset, algorithm, summary, effective, "time")
        draw_panel(axes[1][column], dataset, algorithm, summary, effective, "comparisons")
        label = STYLES[algorithm][0]
        # hình này có hai giá trị q nên ghi rõ
        if dataset == "worst_rk" and algorithm == "rabin_karp":
            label = "Rabin–Karp, q lớn"
        axes[0][column].set_title(label, fontsize=11)

    # thang log-log: O(n) có độ dốc 1, O(n^2) có độ dốc 2
    for ax in axes.flat:
        ax.set_xscale("log")
        ax.set_yscale("log")
        ax.xaxis.set_major_formatter(plain_number)
        ax.yaxis.set_major_formatter(plain_number)
        ax.yaxis.set_major_locator(LogLocator(numticks=10))
        ax.minorticks_off()
        ax.tick_params(labelsize=9.5)
    axes[0][0].set_ylabel("Thời gian (ms)")
    axes[1][0].set_ylabel("Số phép so sánh")
    fig.align_ylabels()

    title = DATASET_TITLES[dataset]
    if quick:
        title += "\nCHẠY THỬ, KHÔNG DÙNG LÀM KẾT QUẢ"
    fig.suptitle(title, fontsize=12)
    fig.supxlabel("n (hai trục đều dùng thang log)", fontsize=11)
    fig.savefig(path, dpi=200)
    plt.close(fig)


def draw_comparison(dataset, summary, path, log_scale, quick):
    """Vẽ chung 4 giải thuật: ô trái là thời gian, ô phải là số phép so sánh."""
    # 15 cm x 8,5 cm để chèn vào Word không phải thu nhỏ
    fig, axes = plt.subplots(1, 2, figsize=(5.9, 3.35), layout="constrained")
    panels = [("time", "Thời gian (ms)"), ("comparisons", "Số phép so sánh")]
    for ax, (quantity, title) in zip(axes, panels):
        clean_axes(ax)
        for algorithm, (marker, line) in LINE_STYLES.items():
            sizes, means, stds = get_series(summary, dataset, algorithm, quantity)
            name, color = STYLES[algorithm]
            # thang log không vẽ được số 0
            if log_scale and min(means) == 0:
                ax.text(0.97, 0.47, f"{name}: 0 phép so sánh", transform=ax.transAxes,
                        ha="right", va="center", fontsize=9)
                continue
            # vét cạn hay trùng chỗ với KMP nên vẽ điểm to hơn
            size = 5
            if algorithm == "brute_force":
                size = 8
            ax.plot(sizes, means, label=name, color=color, marker=marker, linestyle=line,
                    markersize=size, linewidth=1.6)
        if log_scale:
            ax.set_xscale("log")
            ax.set_yscale("log")
            ax.minorticks_off()
            ax.set_xlabel("n (hai trục dùng thang log)", fontsize=10)
        else:
            ax.set_xlabel("n", fontsize=10)
        ax.xaxis.set_major_formatter(plain_number)
        ax.yaxis.set_major_formatter(plain_number)
        ax.tick_params(labelsize=9)
        ax.set_title(title, fontsize=10.5)

    handles, names = axes[0].get_legend_handles_labels()
    fig.legend(handles, names, loc="outside lower center", ncols=4, frameon=False, fontsize=9.5,
               handlelength=3)
    title = DATASET_TITLES[dataset]
    if quick:
        title += "\nCHẠY THỬ, KHÔNG DÙNG LÀM KẾT QUẢ"
    fig.suptitle(title, fontsize=11)
    fig.savefig(path, dpi=300)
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
    effective = read_effective_alphabet(summary)
    save_summary(folder / "summary.csv", summary)
    figures_dir.mkdir(parents=True, exist_ok=True)
    for dataset in NORMAL_DATASETS + [BEST_DATASET] + WORST_DATASETS:
        path = figures_dir / f"{dataset}.png"
        draw_dataset(dataset, summary, effective, path, args.quick)
        print(f"Đã vẽ {path}")

    # bộ thường tăng tuyến tính nên dùng thang thường, bộ xấu nhất chênh nhiều nên dùng thang log
    draw_comparison("english", summary, figures_dir / "compare_english.png", False, args.quick)
    draw_comparison("worst_bf", summary, figures_dir / "compare_worst_bf.png", True, args.quick)
    print("Đã vẽ 2 đồ thị so sánh chung")


if __name__ == "__main__":
    main()
