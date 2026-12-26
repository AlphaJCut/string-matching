"""Đo thời gian và số phép so sánh của 4 thuật toán. Thêm --quick để chạy thử."""

import argparse
import os
import platform
import time

from algorithms import brute_force, horspool, kmp, rabin_karp
from prepare_data import (NORMAL_DATASETS, NORMAL_SIZES, RESULTS_DIR, WORST_DATASETS,
                          WORST_SIZES, patterns_path, text_path, worst_pattern_path, write_csv)

RUNS = 5

RK_BASE = 65536
RK_BIG_PRIME = 10**9 + 7
# q nhỏ để cố tình gây xung đột băm
RK_SMALL_PRIME = 13

CSV_HEADER = ["dataset", "n", "m", "algorithm", "run", "time_ms",
              "comparisons", "matches", "spurious_hits"]


def rabin_karp_big_q(text, pattern):
    return rabin_karp(text, pattern, RK_BASE, RK_BIG_PRIME)


def rabin_karp_small_q(text, pattern):
    return rabin_karp(text, pattern, RK_BASE, RK_SMALL_PRIME)


ALGORITHMS = {
    "brute_force": brute_force,
    "rabin_karp": rabin_karp_big_q,
    "kmp": kmp,
    "horspool": horspool,
}

# bộ worst_rk chỉ so Rabin-Karp ở hai giá trị q
COLLISION_ALGORITHMS = {
    "rabin_karp": rabin_karp_big_q,
    "rabin_karp_q13": rabin_karp_small_q,
}


def read_text(path):
    if not path.exists():
        raise SystemExit(f"Chưa có {path}\nHãy chạy python src/prepare_data.py trước.")
    with open(path, encoding="utf-8", newline="") as f:
        return f.read()


def load_normal_patterns(dataset, n):
    patterns = []
    for line in read_text(patterns_path(dataset)).split("\n"):
        if line == "":
            continue
        size, pattern = line.split("\t")
        if int(size) == n:
            patterns.append(pattern)
    return patterns


def warm_up_and_check(text, pattern, timed_algorithms):
    """Chạy trước 1 lần không tính giờ và kiểm tra kết quả khớp nhau."""
    # lần chạy đầu thường chậm hơn nên không tính giờ
    expected = brute_force(text, pattern)["positions"]
    to_check = dict(ALGORITHMS)
    to_check.update(timed_algorithms)
    del to_check["brute_force"]
    for name, function in to_check.items():
        assert function(text, pattern)["positions"] == expected, f"{name} cho kết quả khác vét cạn"


def measure(dataset, text, patterns, algorithms):
    """Đo mỗi mẫu RUNS lần, trả về các dòng của file CSV."""
    rows = []
    for pattern_index, pattern in enumerate(patterns):
        warm_up_and_check(text, pattern, algorithms)
        for repeat in range(1, RUNS + 1):
            run = pattern_index * RUNS + repeat
            for name, function in algorithms.items():
                # chỉ đo lời gọi thuật toán, đọc file và print nằm ngoài để không lẫn vào thời gian
                start = time.perf_counter()
                result = function(text, pattern)
                end = time.perf_counter()

                time_ms = (end - start) * 1000
                rows.append([dataset, len(text), len(pattern), name, run, f"{time_ms:.6f}",
                             result["comparisons"], len(result["positions"]),
                             result["spurious_hits"]])
    return rows


def save_machine_info(path):
    """Lưu thông tin máy đo."""
    with open(path, "w", encoding="utf-8") as f:
        f.write(f"Python: {platform.python_implementation()} {platform.python_version()}\n")
        f.write(f"Hệ điều hành: {platform.platform()}\n")
        f.write(f"CPU: {platform.processor() or platform.machine()}\n")
        f.write(f"Số nhân logic: {os.cpu_count()}\n")
        f.write(f"Thời điểm đo: {time.strftime('%Y-%m-%d %H:%M:%S')}\n")


def main():
    parser = argparse.ArgumentParser(description="Đo 4 thuật toán so khớp chuỗi")
    parser.add_argument("--quick", action="store_true",
                        help="chỉ chạy 3 mức n nhỏ nhất và 2 mẫu, để thử code")
    args = parser.parse_args()

    normal_sizes = NORMAL_SIZES
    worst_sizes = WORST_SIZES
    output_dir = RESULTS_DIR
    if args.quick:
        normal_sizes = NORMAL_SIZES[:3]
        worst_sizes = WORST_SIZES[:3]
        # để riêng, không ghi đè số liệu đo thật
        output_dir = RESULTS_DIR / "quick"

    begin = time.perf_counter()
    rows = []
    for dataset in NORMAL_DATASETS:
        for n in normal_sizes:
            text = read_text(text_path(dataset, n))
            patterns = load_normal_patterns(dataset, n)
            if args.quick:
                patterns = [patterns[0], patterns[-1]]
            rows += measure(dataset, text, patterns, ALGORITHMS)
            print(f"Xong {dataset}, n = {n}")

    for dataset in WORST_DATASETS:
        algorithms = ALGORITHMS
        if dataset == "worst_rk":
            algorithms = COLLISION_ALGORITHMS
        for n in worst_sizes:
            text = read_text(text_path(dataset, n))
            pattern = read_text(worst_pattern_path(dataset, n))
            rows += measure(dataset, text, [pattern], algorithms)
            print(f"Xong {dataset}, n = {n}")

    # đo xong hết mới ghi, lỗi giữa chừng thì file cũ vẫn còn
    write_csv(output_dir / "raw_results.csv", CSV_HEADER, rows)
    save_machine_info(output_dir / "machine_info.txt")
    print(f"Tổng thời gian: {time.perf_counter() - begin:.1f} giây")
    print(f"Kết quả: {output_dir / 'raw_results.csv'}")


if __name__ == "__main__":
    main()
