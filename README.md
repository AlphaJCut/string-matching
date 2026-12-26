# So khớp chuỗi (String Matching)

Tìm mọi vị trí mẫu P (dài m) xuất hiện trong văn bản T (dài n) bằng 4 thuật toán: Vét cạn, Rabin–Karp, Knuth–Morris–Pratt (KMP) và Boyer–Moore–Horspool. Bài giữa kỳ môn Phân tích và Thiết kế Thuật toán, Đề 14.

## 🎯 Thông số nổi bật

| Thuật toán | Tiền xử lý | Tốt nhất | Xấu nhất | Bộ nhớ phụ |
| :--- | :--- | :--- | :--- | :--- |
| Vét cạn | không có | O(n) | O(n·m) | O(1) |
| Rabin–Karp | O(m) | O(n + m) | O(n·m) | O(1) |
| KMP | O(m) | O(n + m) | O(n + m) | O(m) |
| Horspool | O(m) | O(n/m) | O(n·m) | O(min(m, \|Σ\|)) |

Cột "Tốt nhất" xét khi mẫu không có trong văn bản, riêng Horspool chưa tính tiền xử lý.

- **Rabin–Karp:** d = 65536, q = 10^9 + 7, đối chứng với q = 13
- **Bộ thường:** 8 mức n từ 5.000 đến 640.000, m = 50, mỗi mức 5 mẫu
- **Bộ xấu nhất:** 8 mức n từ 1.000 đến 16.000, m = n // 10
- **Số lần đo:** 5 lần mỗi mẫu
- **Seed:** 42

### Kết quả đo

Thời gian trung bình (ms) ở n = 640.000, m = 50, đo trên máy của nhóm:

| Bộ dữ liệu | Vét cạn | Rabin–Karp | KMP | Horspool |
| :--- | :--- | :--- | :--- | :--- |
| Tiếng Anh | 39,38 | 97,82 | 33,72 | 4,47 |
| Tiếng Việt | 40,63 | 104,44 | 34,44 | 3,02 |
| DNA | 48,45 | 97,22 | 43,72 | 18,52 |
| Nhị phân | 71,99 | 96,35 | 54,92 | 55,82 |

### Cấu hình máy đo

| Mục | Giá trị |
| :--- | :--- |
| Máy | ASUS ROG Strix G614JV |
| CPU | Intel Core i7-13650HX thế hệ 13, 14 nhân, 20 luồng, 2,6 GHz |
| RAM | 32 GB |
| Hệ điều hành | Windows 11 Pro 64-bit (Build 26300) |
| Python | CPython 3.11.9 (64-bit) |

## 📦 Nguồn dữ liệu

| Bộ | Nguồn | Giấy phép |
| :--- | :--- | :--- |
| Tiếng Anh | `bible.txt`, [Canterbury Large Corpus](https://corpus.canterbury.ac.nz/descriptions/) | Trang nguồn không ghi; nội dung là Kinh Thánh bản King James |
| DNA | `E.coli`, cùng bộ Canterbury, hoặc [NCBI NC_000913.3](https://www.ncbi.nlm.nih.gov/nuccore/NC_000913.3) | Canterbury không ghi; NCBI có [chính sách riêng](https://www.ncbi.nlm.nih.gov/home/about/policies/) |
| Tiếng Việt | [corpus.viwiki](https://github.com/undertheseanlp/corpus.viwiki), commit `0b727cc` | Kho không ghi; nội dung từ Wikipedia tiếng Việt (CC BY-SA) |
| Nhị phân | Sinh ngẫu nhiên đều `0` và `1` | Không có |

Ngoài ra có 3 bộ xấu nhất tự sinh, T = `'a' * n`:

| Bộ | Mẫu P | Mục đích |
| :--- | :--- | :--- |
| `worst_bf` | `'a' * (m-1) + 'b'` | Trường hợp xấu nhất của Vét cạn |
| `worst_rk` | `'a' * (m-1) + 'n'` | Mọi cửa sổ xung đột băm khi q = 13 |
| `worst_bmh` | `'b' + 'a' * (m-1)` | Trường hợp xấu nhất của Horspool |

**Làm sạch:**

- Tiếng Anh, tiếng Việt: gộp khoảng trắng và xuống dòng thành một dấu cách.
- Tiếng Việt: bỏ thẻ `<...>` và dấu `==`, chuẩn hóa NFC, bỏ ký tự ngoài BMP và ký tự điều khiển.
- DNA: bỏ dòng `>`, viết hoa, chỉ giữ A, C, G, T.
- File tạo ra lưu UTF-8 không BOM.

**SHA-256 của file gốc** (để đối chiếu với `results/source_sha256.csv` sau khi chạy):

| Nguồn | SHA-256 |
| :--- | :--- |
| `bible.txt` | `4e0a7e8dff7d9c82dbded57305c0ca3cdd3c4ca014db27121782fe9710f4723f` |
| `E.coli` | `9125dfd87315961ef4286f3856098069e050cc3a2abe65735fe43e69d1996f40` |
| `viwiki/` (99 bài đầu theo thứ tự đọc) | `6c659c86252cb2a51ea53013a81a4c17c291a77664bb07a94d25f24e6a5955ac` |

## 🛠 Cài đặt

### 1. Clone repository

```powershell
git clone https://github.com/AlphaJCut/string-matching.git
cd string-matching
```

### 2. Cài đặt thư viện (Python 3.10 trở lên)

**Windows (PowerShell):**

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
```

Nếu PowerShell báo lỗi `running scripts is disabled`, gõ lệnh sau rồi kích hoạt lại (chỉ có tác dụng trong cửa sổ đang mở):

```powershell
Set-ExecutionPolicy -Scope Process -ExecutionPolicy RemoteSigned
```

**macOS (Terminal):**

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
```

Mỗi lần mở cửa sổ PowerShell hoặc Terminal mới cần kích hoạt lại: Windows gõ `.\.venv\Scripts\Activate.ps1`, macOS gõ `source .venv/bin/activate`. Sau đó cả hai đều dùng lệnh `python`. Các lệnh cho macOS chưa được chạy thử trên máy thật.

### 3. Tải dữ liệu

Repo chỉ có code, không kèm dữ liệu, nên cần tải file gốc trước khi chạy. Các lệnh dưới đây tạo thư mục `raw_sources/` gồm `bible.txt`, `E.coli` và `viwiki/`. File `large.zip` lấy từ bản lưu trên Internet Archive, vì [trang gốc](https://corpus.canterbury.ac.nz/resources/large.zip) có lúc không truy cập được.

**Windows (PowerShell):**

```powershell
curl.exe -L -o large.zip "https://web.archive.org/web/20260420114354/https://corpus.canterbury.ac.nz/resources/large.zip"
Expand-Archive large.zip -DestinationPath raw_sources
git clone -c core.autocrlf=false https://github.com/undertheseanlp/corpus.viwiki.git ../corpus.viwiki
git -C ../corpus.viwiki checkout 0b727cc
Copy-Item -Recurse ../corpus.viwiki/viwiki raw_sources/viwiki
```

**macOS (Terminal):**

```bash
curl -L -o large.zip "https://web.archive.org/web/20260420114354/https://corpus.canterbury.ac.nz/resources/large.zip"
unzip large.zip -d raw_sources
git clone https://github.com/undertheseanlp/corpus.viwiki.git ../corpus.viwiki
git -C ../corpus.viwiki checkout 0b727cc
cp -R ../corpus.viwiki/viwiki raw_sources/viwiki
```

Nếu dùng DNA của NCBI thì tải dạng FASTA và đặt vào `raw_sources/NC_000913.3.fasta`.

## 🚀 Sử dụng

Các lệnh dưới đây giống nhau trên Windows và macOS.

### 1. Kiểm thử

```bash
python src/test_correctness.py
```

### 2. Chuẩn bị dữ liệu

```bash
python src/prepare_data.py
```

Lệnh này đọc file gốc trong `raw_sources/` rồi tạo thư mục `data/`. Phải chạy trước khi đo.

### 3. Đo thời gian và vẽ đồ thị

```bash
python src/benchmark.py
python src/plot_results.py
```

Thêm `--quick` vào cả hai lệnh để chạy thử vài giây, kết quả nằm riêng trong `results/quick/`.

### 4. Xem kết quả

Repo không kèm sẵn kết quả. Thư mục `results/` được tạo ra sau khi chạy lần lượt bước 2 và bước 3:

- `results/summary.csv`: thời gian và số phép so sánh trung bình, độ lệch chuẩn
- `results/figures/`: 7 đồ thị, mỗi bộ dữ liệu một hình
- `results/dataset_stats.csv`: kích thước và bảng chữ cái của từng văn bản
- `results/source_sha256.csv`: SHA-256 của file gốc

### 5. Thử với văn bản tự nhập

```bash
python src/string_matching.py
```

Chọn một thuật toán hoặc chạy cả 4, rồi nhập văn bản và mẫu để xem vị trí khớp và số phép so ký tự.

**Lưu ý:** nếu gặp `UnicodeEncodeError` khi in tiếng Việt trên Windows, gõ `$env:PYTHONUTF8=1` rồi chạy lại.

## 📁 Cấu trúc thư mục

```text
string-matching/
├── src/
│   ├── algorithms.py          # 4 thuật toán
│   ├── string_matching.py     # Nhập văn bản, mẫu và chạy thử
│   ├── test_correctness.py    # Kiểm thử
│   ├── prepare_data.py        # Làm sạch dữ liệu
│   ├── benchmark.py           # Đo thời gian, đếm phép so sánh
│   └── plot_results.py        # Tổng hợp số liệu, vẽ đồ thị
├── raw_sources/               # File gốc tự tải, không đưa lên GitHub
├── data/                      # Dữ liệu đã làm sạch, tạo ra khi chạy, không đưa lên GitHub
├── results/                   # Tạo ra khi chạy, không đưa lên GitHub
│   ├── raw_results.csv        # Số liệu từng lần đo
│   ├── summary.csv            # Trung bình, độ lệch chuẩn
│   ├── dataset_stats.csv      # Thống kê từng văn bản
│   ├── source_sha256.csv      # SHA-256 của file gốc
│   ├── machine_info.txt       # Thông tin máy đo
│   └── figures/               # Đồ thị
├── requirements.txt
└── README.md
```

## 🔧 Công nghệ

- Python 3.11.9 (thư viện chuẩn)
- Matplotlib 3.10.8

## 👤 Tác giả

- **AlphaJCut** - [GitHub](https://github.com/AlphaJCut)
- `[NHÓM ĐIỀN]`
- `[NHÓM ĐIỀN]`

## 📄 License

`[NHÓM ĐIỀN]`
