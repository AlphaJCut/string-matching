"""Chạy thử thuật toán so khớp chuỗi với văn bản và mẫu tự nhập."""

import sys
import unicodedata

from algorithms import brute_force, rabin_karp, kmp, horspool

ALGORITHMS = {
    "1": ("Vét cạn", brute_force),
    "2": ("Rabin-Karp", rabin_karp),
    "3": ("KMP", kmp),
    "4": ("Horspool", horspool),
}

# văn bản dài hơn thì xuống dòng, dấu ^ sẽ lệch nên không vẽ
MAX_MARK_LENGTH = 70


def use_utf8():
    # để nhập và in tiếng Việt không lỗi trên Windows
    sys.stdin.reconfigure(encoding="utf-8")
    sys.stdout.reconfigure(encoding="utf-8")


def read_string(prompt):
    """Đọc một dòng, bắt nhập lại nếu để trống."""
    while True:
        value = input(prompt)
        if value != "":
            # cùng một chữ có dấu có thể gõ ra 2 dạng mã, đưa về NFC mới so được
            return unicodedata.normalize("NFC", value)
        print("Không được để trống.")


def read_choice():
    """Hỏi người dùng muốn chạy thuật toán nào."""
    print("\nChọn thuật toán:")
    for key, (name, _) in ALGORITHMS.items():
        print(f"  {key}. {name}")
    print("  5. Chạy cả 4 để so sánh")
    print("  0. Thoát")

    while True:
        choice = input("Lựa chọn: ").strip()
        if choice in ALGORITHMS or choice in ("0", "5"):
            return choice
        print("Chỉ nhập số từ 0 đến 5.")


def print_marks(text, positions):
    """In văn bản, đặt dấu ^ dưới chỗ bắt đầu của mỗi lần khớp."""
    marks = [" "] * len(text)
    for position in positions:
        marks[position] = "^"
    print("  " + text)
    print("  " + "".join(marks))


def print_result(name, text, result):
    positions = result["positions"]

    print(f"\n[{name}]")
    if len(positions) == 0:
        print("  Không tìm thấy mẫu.")
    else:
        if len(text) <= MAX_MARK_LENGTH:
            print_marks(text, positions)
        print(f"  Số lần khớp: {len(positions)}")
        print(f"  Vị trí (đếm từ 0): {positions}")
    print(f"  Số phép so ký tự: {result['comparisons']}")

    # chỉ Rabin-Karp có dùng mã băm
    if name == "Rabin-Karp":
        print(f"  Số lần trùng mã băm: {result['hash_hits']}")
        print(f"  Số xung đột giả: {result['spurious_hits']}")


def main():
    use_utf8()
    print("CHƯƠNG TRÌNH SO KHỚP CHUỖI")

    while True:
        choice = read_choice()
        if choice == "0":
            break

        text = read_string("Nhập văn bản T: ")
        pattern = read_string("Nhập mẫu P: ")
        print(f"n = {len(text)}, m = {len(pattern)}")

        if choice == "5":
            selected = list(ALGORITHMS.values())
        else:
            selected = [ALGORITHMS[choice]]

        for name, function in selected:
            result = function(text, pattern)
            print_result(name, text, result)


if __name__ == "__main__":
    try:
        main()
    except (KeyboardInterrupt, EOFError):
        # bấm Ctrl+C thì thoát, không in lỗi dài
        print("\nĐã thoát.")
