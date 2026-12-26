"""Bốn thuật toán so khớp chuỗi. comparisons chỉ đếm số lần so ký tự T[i] với P[j]."""


def make_result(positions, comparisons, hash_hits=0, spurious_hits=0):
    return {
        "positions": positions,
        "comparisons": comparisons,
        "hash_hits": hash_hits,
        "spurious_hits": spurious_hits,
    }


def is_trivial_case(n, m):
    # mẫu rỗng hoặc dài hơn văn bản thì không có vị trí khớp
    return m == 0 or m > n


def brute_force(text, pattern):
    """Vét cạn: thử mọi vị trí bắt đầu. O(n*m)."""
    n = len(text)
    m = len(pattern)
    if is_trivial_case(n, m):
        return make_result([], 0)

    positions = []
    comparisons = 0

    # vị trí cuối là n - m, sau đó không còn đủ m ký tự
    for i in range(n - m + 1):
        j = 0
        # so từ trái sang phải, gặp ký tự khác thì dừng ngay
        while j < m:
            comparisons += 1
            if text[i + j] != pattern[j]:
                break
            j += 1

        # đi hết mẫu mà không lệch là khớp
        if j == m:
            positions.append(i)

    return make_result(positions, comparisons)


def rabin_karp(text, pattern, d=65536, q=10**9 + 7):
    """Rabin-Karp: so mã băm trước, trùng thì so lại từng ký tự."""
    n = len(text)
    m = len(pattern)
    if is_trivial_case(n, m):
        return make_result([], 0)

    positions = []
    comparisons = 0
    hash_hits = 0
    spurious_hits = 0

    # d^(m-1) mod q: hệ số của ký tự đầu cửa sổ, dùng khi bỏ ký tự đó
    high_power = 1
    for _ in range(m - 1):
        high_power = (high_power * d) % q

    # băm mẫu và cửa sổ đầu tiên, coi chuỗi như số viết theo cơ số d
    pattern_hash = 0
    window_hash = 0
    for k in range(m):
        pattern_hash = (pattern_hash * d + ord(pattern[k])) % q
        window_hash = (window_hash * d + ord(text[k])) % q

    for i in range(n - m + 1):
        # khác mã băm thì chắc chắn khác chuỗi, bỏ qua luôn
        if window_hash == pattern_hash:
            hash_hits += 1

            # trùng mã băm chưa chắc trùng chuỗi nên phải so lại từng ký tự
            j = 0
            while j < m:
                comparisons += 1
                if text[i + j] != pattern[j]:
                    break
                j += 1

            if j == m:
                positions.append(i)
            else:
                # xung đột giả: trùng mã băm nhưng chuỗi khác nhau
                spurious_hits += 1

        if i < n - m:
            # băm cuộn O(1): bỏ text[i], thêm text[i + m]
            # không cần cộng thêm q vì % của Python không ra số âm
            window_hash = (window_hash - ord(text[i]) * high_power) % q
            window_hash = (window_hash * d + ord(text[i + m])) % q

    return make_result(positions, comparisons, hash_hits, spurious_hits)


def build_lps(pattern):
    """lps[i]: độ dài tiền tố dài nhất, khác chính P[0..i], cũng là hậu tố của P[0..i]."""
    m = len(pattern)
    lps = [0] * m
    length = 0
    # lps[0] luôn bằng 0 nên bắt đầu từ 1
    i = 1

    while i < m:
        # khớp thêm 1 ký tự thì tiền tố dài thêm 1
        if pattern[i] == pattern[length]:
            length += 1
            lps[i] = length
            i += 1
        elif length > 0:
            # lệch thì thử tiền tố ngắn hơn, giữ nguyên i để so lại
            length = lps[length - 1]
        else:
            lps[i] = 0
            i += 1

    return lps


def kmp(text, pattern):
    """KMP: khi lệch thì lùi j theo bảng lps, không lùi i. O(n + m)."""
    n = len(text)
    m = len(pattern)
    if is_trivial_case(n, m):
        return make_result([], 0)

    positions = []
    comparisons = 0
    # so P với P ở bước này không tính vào comparisons
    lps = build_lps(pattern)

    # i là vị trí trong văn bản, j là số ký tự mẫu đã khớp
    i = 0
    j = 0

    while i < n:
        comparisons += 1
        if text[i] == pattern[j]:
            i += 1
            j += 1
            if j == m:
                positions.append(i - m)
                # không đặt j = 0 vì sẽ sót các lần khớp chồng lấn
                j = lps[j - 1]
        # lệch thì chỉ lùi j: phần đầu mẫu dài lps[j-1] đã khớp sẵn nên i không phải lùi
        elif j > 0:
            j = lps[j - 1]
        else:
            i += 1

    return make_result(positions, comparisons)


def build_shift_table(pattern):
    """Khoảng cách từ lần xuất hiện cuối của mỗi ký tự đến cuối mẫu, bỏ ký tự cuối."""
    m = len(pattern)
    shift_table = {}
    # bỏ ký tự cuối vì độ dịch của nó là 0, cửa sổ sẽ đứng yên
    for k in range(m - 1):
        # ký tự lặp lại thì ghi đè, giữ độ dịch nhỏ nhất để không nhảy quá
        shift_table[pattern[k]] = m - 1 - k
    return shift_table


def horspool(text, pattern):
    """Horspool: so từ phải sang trái, dịch theo ký tự cuối cửa sổ."""
    n = len(text)
    m = len(pattern)
    if is_trivial_case(n, m):
        return make_result([], 0)

    positions = []
    comparisons = 0
    shift_table = build_shift_table(pattern)

    i = 0
    while i <= n - m:
        # so từ cuối mẫu về đầu
        j = m - 1
        while j >= 0:
            comparisons += 1
            if text[i + j] != pattern[j]:
                break
            j -= 1

        # lùi qua đầu mẫu là khớp hết
        if j < 0:
            positions.append(i)

        # dịch để ký tự cuối cửa sổ thẳng hàng với chỗ gần cuối nhất của nó trong mẫu
        # ký tự không có trong bảng dịch thì nhảy luôn m ô
        last_char = text[i + m - 1]
        i += shift_table.get(last_char, m)

    return make_result(positions, comparisons)
