"""Danh sách công ty bị chặn (assets/chan-cong-ty.json): không đưa vào bản tin video, chú thích hay timviecso.vn.

So khớp không dấu, chữ thường, theo trọn từ (ghép các từ liền nhau), nên "NhoNho", "Nho Nho", "NHO-NHO", "nhonho.vn"
đều khớp "nhonho", còn "nho nhom" thì không.

Ví dụ:
  python3 -m autopost.chan kiem out/bangtin.json out/caption-facebook.txt   # dừng (mã 1) nếu file nhắc công ty bị chặn
"""

import json
import sys
import unicodedata
from pathlib import Path

FILE = Path(__file__).resolve().parent.parent / "assets" / "chan-cong-ty.json"


def _words(text):
    s = str(text or "").replace("đ", "d").replace("Đ", "D")
    s = unicodedata.normalize("NFD", s).encode("ascii", "ignore").decode().lower()
    return "".join(c if c.isalnum() else " " for c in s).split()


def _flat(text):
    return "".join(_words(text))


def _load():
    data = json.loads(FILE.read_text(encoding="utf-8"))
    return [(c["ten"], [_flat(k) for k in c.get("khop") or [c["ten"]] if _flat(k)]) for c in data["cong_ty"]]


BLOCKED = _load()


def blocked(*texts):
    """Trả về tên công ty bị chặn nếu một trong các chuỗi nhắc tới nó, không thì None."""
    words = [w for t in texts if t for w in _words(t)]
    for name, keys in BLOCKED:
        for key in keys:
            for i in range(len(words)):
                joined = ""
                for w in words[i:]:
                    joined += w
                    if joined == key:
                        return name
                    if len(joined) >= len(key) or not key.startswith(joined):
                        break
    return None


def check_files(paths):
    """Danh sách (file, công ty) cho các file có nhắc công ty bị chặn."""
    hits = []
    for p in paths:
        p = Path(p)
        if p.is_file():
            name = blocked(p.read_text(encoding="utf-8", errors="ignore"))
            if name:
                hits.append((str(p), name))
    return hits


def main(argv=None):
    argv = sys.argv[1:] if argv is None else argv
    if len(argv) < 2 or argv[0] != "kiem":
        print(__doc__)
        return 2
    hits = check_files(argv[1:])
    for f, name in hits:
        print(f"CHẶN: {f} nhắc {name}. Bỏ tin/câu đó rồi chạy lại.")
    if not hits:
        print("Không có công ty bị chặn.")
    return 1 if hits else 0


if __name__ == "__main__":
    sys.exit(main())
