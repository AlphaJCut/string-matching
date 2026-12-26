"""Làm sạch file gốc trong raw_sources/ và tạo dữ liệu trong data/."""

import csv
import hashlib
import os
import random
import re
import unicodedata
from collections import Counter
from pathlib import Path

SEED = 42

# n nhân đôi mỗi mức để dễ nhìn tốc độ tăng
NORMAL_SIZES = [5000, 10000, 20000, 40000, 80000, 160000, 320000, 640000]
NORMAL_M = 50

# bộ xấu nhất chạy O(n^2) nên n nhỏ hơn
WORST_SIZES = [1000, 2000, 4000, 6000, 8000, 10000, 12000, 16000]

NORMAL_DATASETS = ["english", "vietnamese", "dna", "binary"]
WORST_DATASETS = ["worst_bf", "worst_rk", "worst_bmh"]

# cắt mẫu ở nhiều chỗ khác nhau trong văn bản
PATTERN_POSITIONS = [0.20, 0.50, 0.75, 0.90]

ROOT = Path(__file__).resolve().parent.parent
RAW_DIR = ROOT / "raw_sources"
DATA_DIR = ROOT / "data"
RESULTS_DIR = ROOT / "results"


def text_path(dataset, n):
    return DATA_DIR / dataset / f"{dataset}_{n // 1000}k.txt"


def patterns_path(dataset):
    return DATA_DIR / dataset / "patterns_m50.txt"


def worst_pattern_path(dataset, n):
    return DATA_DIR / dataset / f"{dataset}_{n // 1000}k_pattern.txt"


def write_text(path, text):
    path.parent.mkdir(parents=True, exist_ok=True)
    # newline="" để Windows không đổi ký tự xuống dòng
    with open(path, "w", encoding="utf-8", newline="") as f:
        f.write(text)


def write_csv(path, header, rows):
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w", encoding="utf-8", newline="") as f:
        writer = csv.writer(f)
        writer.writerow(header)
        writer.writerows(rows)


def read_raw_file(path):
    if not path.exists():
        raise SystemExit(f"Thiếu file gốc: {path}\nXem mục 'Nguồn dữ liệu' trong README.md.")
    # đọc dạng byte vì SHA-256 tính trên file gốc
    with open(path, "rb") as f:
        return f.read()


def collapse_spaces(text):
    # gộp khoảng trắng và xuống dòng để mỗi mẫu nằm gọn một dòng
    return " ".join(text.split())


def clean_english(text):
    return collapse_spaces(text)


def clean_vietnamese(text):
    """Bỏ thẻ, chuẩn hóa NFC, bỏ ký tự ngoài BMP và ký tự điều khiển."""
    text = re.sub(r"<[^<>]*>", " ", text)
    text = re.sub(r"={2,}", " ", text)

    # NFC: chữ và dấu gộp thành 1 ký tự
    text = unicodedata.normalize("NFC", text)

    kept = []
    for ch in text:
        if ch.isspace():
            kept.append(" ")
        # ngoài BMP (như emoji) thì mã vượt d = 65536 của Rabin-Karp
        elif ord(ch) > 0xFFFF:
            continue
        elif unicodedata.category(ch).startswith("C"):
            continue
        else:
            kept.append(ch)
    return collapse_spaces("".join(kept))


def clean_dna(text):
    """Bỏ dòng tiêu đề FASTA, chỉ giữ A, C, G, T."""
    kept_lines = []
    for line in text.splitlines():
        if not line.startswith(">"):
            kept_lines.append(line)
    text = "".join(kept_lines).upper()
    # bỏ ký tự lạ như N ở chỗ chưa đọc rõ
    text = re.sub(r"[^ACGT]", "", text)
    assert set(text) == set("ACGT"), "DNA phải có đúng 4 ký tự A, C, G, T"
    return text


def load_english():
    path = RAW_DIR / "bible.txt"
    raw = read_raw_file(path)
    info = [path.name, 1, len(raw), hashlib.sha256(raw).hexdigest()]
    return clean_english(raw.decode("utf-8")), info


def load_dna():
    path = RAW_DIR / "NC_000913.3.fasta"
    if not path.exists():
        path = RAW_DIR / "E.coli"
    raw = read_raw_file(path)
    info = [path.name, 1, len(raw), hashlib.sha256(raw).hexdigest()]
    return clean_dna(raw.decode("ascii")), info


def load_vietnamese():
    """Ghép các bài viết theo thứ tự đã xáo cho tới khi đủ dài."""
    folder = RAW_DIR / "viwiki"
    if not folder.is_dir():
        raise SystemExit(f"Thiếu thư mục: {folder}\nXem mục 'Nguồn dữ liệu' trong README.md.")

    names = []
    for name in os.listdir(folder):
        if name.endswith(".txt"):
            names.append(name)
    # sắp xếp trước rồi mới xáo để máy nào cũng ra cùng thứ tự
    names.sort(key=lambda name: unicodedata.normalize("NFC", name))
    random.Random(SEED).shuffle(names)

    sha = hashlib.sha256()
    articles = []
    total_bytes = 0
    total_chars = 0
    for name in names:
        raw = read_raw_file(folder / name)
        sha.update(raw)
        total_bytes += len(raw)
        article = clean_vietnamese(raw.decode("utf-8-sig"))
        articles.append(article)
        total_chars += len(article)
        if total_chars >= max(NORMAL_SIZES):
            break

    text = unicodedata.normalize("NFC", " ".join(articles))
    info = ["viwiki/ (ghép theo thứ tự đọc)", len(articles), total_bytes, sha.hexdigest()]
    return text, info


def make_binary():
    # seed cố định để chạy lại ra đúng dữ liệu cũ
    rng = random.Random(SEED)
    text = "".join(rng.choices("01", k=max(NORMAL_SIZES)))
    assert set(text) == {"0", "1"}, "Chuỗi nhị phân chỉ được chứa '0' và '1'"
    return text


def make_absent_pattern(text, sample, rng):
    """Xáo ký tự của mẫu cho tới khi không còn trong văn bản."""
    letters = list(sample)
    for _ in range(1000):
        # xáo mẫu thật nên vẫn gồm các ký tự hay gặp
        rng.shuffle(letters)
        candidate = "".join(letters)
        if candidate not in text:
            return candidate
    raise ValueError("Không tạo được mẫu vắng mặt")


def make_patterns(text, m, rng):
    """4 mẫu cắt từ văn bản và 1 mẫu không có trong văn bản."""
    patterns = []
    for position in PATTERN_POSITIONS:
        start = int(len(text) * position)
        pattern = text[start:start + m]
        while pattern in patterns:
            start += 1
            pattern = text[start:start + m]
        assert len(pattern) == m
        patterns.append(pattern)
    patterns.append(make_absent_pattern(text, patterns[0], rng))
    return patterns


def effective_alphabet_size(text):
    """1 / tổng bình phương tần suất các ký tự."""
    total = 0.0
    # tổng p^2 là xác suất 2 ký tự ngẫu nhiên trùng nhau
    for count in Counter(text).values():
        p = count / len(text)
        total += p * p
    return 1 / total


def save_normal_dataset(dataset, full_text):
    """Lưu 8 mức n và các mẫu của một bộ dữ liệu."""
    if len(full_text) < max(NORMAL_SIZES):
        raise SystemExit(f"Bộ {dataset} chỉ có {len(full_text)} ký tự sau làm sạch, "
                         f"cần ít nhất {max(NORMAL_SIZES)}.")
    rng = random.Random(SEED)
    stats = []
    pattern_lines = []
    for n in NORMAL_SIZES:
        # các mức n cắt từ cùng một văn bản nên so được với nhau
        text = full_text[:n]
        write_text(text_path(dataset, n), text)
        for pattern in make_patterns(text, NORMAL_M, rng):
            pattern_lines.append(f"{n}\t{pattern}\n")
        stats.append([dataset, n, len(text.encode("utf-8")), len(set(text)),
                      round(effective_alphabet_size(text), 4)])
    write_text(patterns_path(dataset), "".join(pattern_lines))
    return stats


def save_worst_datasets():
    """Tạo 3 bộ xấu nhất với m = n // 10."""
    for n in WORST_SIZES:
        m = n // 10
        text = "a" * n
        patterns = {
            # vét cạn khớp m-1 ký tự rồi mới sai
            "worst_bf": "a" * (m - 1) + "b",
            # ord('n') - ord('a') = 13 nên với q = 13 luôn trùng mã băm
            "worst_rk": "a" * (m - 1) + "n",
            # Horspool so tới đầu mẫu mới sai, rồi chỉ dịch được 1 ô
            "worst_bmh": "b" + "a" * (m - 1),
        }
        for dataset in WORST_DATASETS:
            write_text(text_path(dataset, n), text)
            write_text(worst_pattern_path(dataset, n), patterns[dataset])


def main():
    english, english_info = load_english()
    vietnamese, vietnamese_info = load_vietnamese()
    dna, dna_info = load_dna()
    texts = {
        "english": english,
        "vietnamese": vietnamese,
        "dna": dna,
        "binary": make_binary(),
    }

    stats = []
    for dataset in NORMAL_DATASETS:
        stats += save_normal_dataset(dataset, texts[dataset])
        print(f"Đã tạo bộ {dataset}")
    save_worst_datasets()
    print("Đã tạo 3 bộ xấu nhất")

    write_csv(RESULTS_DIR / "dataset_stats.csv",
              ["dataset", "n", "utf8_bytes", "alphabet_size", "effective_alphabet"], stats)
    write_csv(RESULTS_DIR / "source_sha256.csv",
              ["source", "files", "bytes", "sha256"],
              [english_info, vietnamese_info, dna_info])
    print("Xong. Thống kê nằm trong results/dataset_stats.csv")


if __name__ == "__main__":
    main()
