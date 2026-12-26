"""Kiểm thử 4 thuật toán."""

import csv
import random
import sys
import unicodedata

from algorithms import brute_force, rabin_karp, kmp, horspool, build_lps
from prepare_data import OTHER_LETTERS, TESTS_DIR, WORST_DATASETS, make_worst_patterns

SEED = 42

RANDOM_CASES = 2000

SMALL_TESTS_PATH = TESTS_DIR / "small" / "small_n0-n54_dap_an.csv"


def expected_positions(text, pattern):
    """Đáp án để đối chiếu, tìm bằng cách cắt chuỗi."""
    positions = []
    m = len(pattern)
    if m == 0:
        return positions
    # viết riêng, không dùng lại algorithms.py, để bắt được lỗi cả 4 cùng sai
    for i in range(len(text) - m + 1):
        if text[i:i + m] == pattern:
            positions.append(i)
    return positions


def check_equal(actual, expected, message):
    if actual != expected:
        raise AssertionError(f"{message}: nhận {actual}, cần {expected}")


def check_all(text, pattern):
    """Chạy 4 thuật toán trên một ca và so với đáp án."""
    expected = expected_positions(text, pattern)
    results = {
        "brute_force": brute_force(text, pattern),
        "rabin_karp": rabin_karp(text, pattern),
        # q nhỏ thì nhiều xung đột, kiểm tra bước so lại có lọc hết không
        "rabin_karp q=13": rabin_karp(text, pattern, q=13),
        "kmp": kmp(text, pattern),
        "horspool": horspool(text, pattern),
    }

    for name, result in results.items():
        case = f"{name}, T={text[:60]!r} (n={len(text)}), P={pattern[:60]!r}"
        check_equal(result["positions"], expected, case)

        if name.startswith("rabin_karp"):
            # trùng mã băm thì hoặc khớp thật, hoặc là xung đột giả
            check_equal(result["hash_hits"],
                        len(expected) + result["spurious_hits"],
                        case + ", hash_hits")
        else:
            check_equal(result["hash_hits"], 0, case + ", hash_hits")
            check_equal(result["spurious_hits"], 0, case + ", spurious_hits")

    return expected


def test_small_file():
    """Chạy bộ test nhỏ, đáp án ghi sẵn trong tệp."""
    with open(SMALL_TESTS_PATH, encoding="utf-8", newline="") as f:
        cases = list(csv.DictReader(f))

    for case in cases:
        name = f"tệp test nhỏ, ca {case['id']}"
        text = case["text"]
        pattern = case["pattern"]
        check_equal(len(text), int(case["n"]), name + ", n")
        check_equal(len(pattern), int(case["m"]), name + ", m")

        # cột positions ghi các vị trí khớp, cách nhau bằng dấu cách
        positions = []
        for value in case["positions"].split():
            positions.append(int(value))
        check_equal(check_all(text, pattern), positions, name)

    print(f"     {len(cases)} ca trong {SMALL_TESTS_PATH.name}")


def test_pattern_longer_than_text():
    check_equal(check_all("abc", "abcd"), [], "m > n")
    check_equal(check_all("", "a"), [], "văn bản rỗng")


def test_same_length():
    check_equal(check_all("abc", "abc"), [0], "m == n, khớp")
    check_equal(check_all("abc", "abd"), [], "m == n, không khớp")
    check_equal(check_all("a", "a"), [0], "m == n == 1")


def test_empty_pattern():
    check_equal(check_all("abc", ""), [], "mẫu rỗng")
    check_equal(check_all("", ""), [], "cả hai rỗng")


def test_not_found():
    check_equal(check_all("ACGTACGTACGT", "GGG"), [], "không tồn tại")
    check_equal(check_all("aaaaaaaa", "b"), [], "ký tự lạ")


def test_first_and_last_position():
    check_equal(check_all("xyz123xyz", "xyz"), [0, 6], "đầu và cuối")


def test_overlapping():
    check_equal(check_all("aaaaa", "aa"), [0, 1, 2, 3], "chồng lấn aa")
    check_equal(check_all("abababa", "aba"), [0, 2, 4], "chồng lấn aba")


def test_vietnamese_nfc():
    text = "Trường học của trường em ở trường làng, đường rất đẹp."
    text = unicodedata.normalize("NFC", text)
    pattern = unicodedata.normalize("NFC", "trường")
    check_equal(check_all(text, pattern), [15, 27], "tiếng Việt NFC")

    # NFD tách dấu thành ký tự riêng nên không tìm thấy trong văn bản NFC
    pattern_nfd = unicodedata.normalize("NFD", pattern)
    check_equal(check_all(text, pattern_nfd), [], "mẫu NFD")
    pattern_nfc = unicodedata.normalize("NFC", pattern_nfd)
    check_equal(check_all(text, pattern_nfc), [15, 27], "NFD đổi sang NFC")


def test_random():
    rng = random.Random(SEED)
    alphabets = ["01", "ACGT", "abcdefghijklmnopqrstuvwxyz ", "aăâđêôơưếộ "]
    cases_with_match = 0

    for _ in range(RANDOM_CASES):
        alphabet = rng.choice(alphabets)
        n = rng.randint(1, 200)
        text = "".join(rng.choices(alphabet, k=n))

        if rng.random() < 0.5:
            # cắt mẫu từ văn bản để chắc chắn có chỗ khớp
            start = rng.randint(0, n - 1)
            end = rng.randint(start + 1, n)
            pattern = text[start:end]
        else:
            # sinh mẫu riêng, phần lớn sẽ không khớp
            m = rng.randint(1, 12)
            pattern = "".join(rng.choices(alphabet, k=m))

        if len(check_all(text, pattern)) > 0:
            cases_with_match += 1

    print(f"     {RANDOM_CASES} ca, trong đó {cases_with_match} ca có khớp")


def test_lps():
    check_equal(build_lps("ababc"), [0, 0, 1, 2, 0], "lps ababc")
    check_equal(build_lps("aabaaab"), [0, 1, 0, 1, 2, 2, 3], "lps aabaaab")


def test_comparisons_small_example():
    # ví dụ nhỏ, có thể đếm tay để đối chiếu
    check_equal(brute_force("aaaa", "ab")["comparisons"], 6, "đếm vét cạn")
    check_equal(rabin_karp("aaaa", "ab")["comparisons"], 0, "đếm Rabin-Karp")
    check_equal(kmp("aaaa", "ab")["comparisons"], 7, "đếm KMP")
    check_equal(horspool("aaaa", "ab")["comparisons"], 3, "đếm Horspool")


def test_worst_case_counts():
    n = 1000
    m = n // 10
    windows = n - m + 1
    text = "a" * n

    # sai ở ký tự cuối nên cửa sổ nào cũng so đủ m ký tự
    pattern = "a" * (m - 1) + "b"
    check_all(text, pattern)
    check_equal(brute_force(text, pattern)["comparisons"], windows * m,
                "vét cạn xấu nhất")
    if kmp(text, pattern)["comparisons"] > 2 * n:
        raise AssertionError("KMP so nhiều hơn 2n lần")

    # ord('n') - ord('a') = 13 nên q = 13 luôn trùng mã băm
    pattern = "a" * (m - 1) + "n"
    check_all(text, pattern)
    small_q = rabin_karp(text, pattern, q=13)
    check_equal(small_q["spurious_hits"], windows, "xung đột với q = 13")
    check_equal(small_q["comparisons"], windows * m, "phép so với q = 13")

    large_q = rabin_karp(text, pattern)
    check_equal(large_q["spurious_hits"], 0, "xung đột với q lớn")
    check_equal(large_q["comparisons"], 0, "phép so với q lớn")


def test_best_case_counts():
    n = 1000
    m = 50
    text = "a" * n
    for letter in OTHER_LETTERS:
        pattern = letter * m
        check_equal(check_all(text, pattern), [], "bộ tốt nhất không có chỗ khớp")
        check_equal(brute_force(text, pattern)["comparisons"], n - m + 1, "vét cạn tốt nhất")
        check_equal(rabin_karp(text, pattern)["comparisons"], 0, "Rabin-Karp tốt nhất")
        check_equal(kmp(text, pattern)["comparisons"], n, "KMP tốt nhất")
        check_equal(horspool(text, pattern)["comparisons"], n // m, "Horspool tốt nhất")


def test_worst_patterns():
    """Cả 5 mẫu của mỗi bộ xấu nhất đều phải ra số phép so lớn nhất."""
    n = 1000
    m = n // 10
    most = (n - m + 1) * m
    text = "a" * n
    for dataset in WORST_DATASETS:
        patterns = make_worst_patterns(dataset, m)
        check_equal(len(set(patterns)), 5, f"{dataset}, số mẫu khác nhau")
        for pattern in patterns:
            check_all(text, pattern)
            if dataset == "worst_bf":
                result = brute_force(text, pattern)
            elif dataset == "worst_rk":
                result = rabin_karp(text, pattern, q=13)
                check_equal(result["spurious_hits"], n - m + 1, "xung đột với q = 13")
            else:
                result = horspool(text, pattern)
            check_equal(result["comparisons"], most, f"{dataset}, số phép so")


def main():
    # để Windows in được tiếng Việt
    sys.stdout.reconfigure(encoding="utf-8")

    tests = [
        ("Bộ test nhỏ có đáp án", test_small_file),
        ("m > n", test_pattern_longer_than_text),
        ("m == n", test_same_length),
        ("Mẫu rỗng", test_empty_pattern),
        ("Mẫu không tồn tại", test_not_found),
        ("Khớp ở đầu và cuối", test_first_and_last_position),
        ("Khớp chồng lấn", test_overlapping),
        ("Tiếng Việt NFC", test_vietnamese_nfc),
        ("Ngẫu nhiên", test_random),
        ("Bảng lps của KMP", test_lps),
        ("Đếm phép so, ví dụ nhỏ", test_comparisons_small_example),
        ("Đếm phép so, bộ tốt nhất", test_best_case_counts),
        ("Đếm phép so, bộ xấu nhất", test_worst_case_counts),
        ("Đủ 5 mẫu cho mỗi bộ xấu nhất", test_worst_patterns),
    ]

    for name, test_function in tests:
        test_function()
        print(f"[OK] {name}")

    print(f"Tất cả {len(tests)} nhóm kiểm thử đều đạt.")


if __name__ == "__main__":
    main()
