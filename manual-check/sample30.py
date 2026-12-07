import csv
import json
import random
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
sys.path.insert(0, str(ROOT))
from score_address import GOLD, find_term  # noqa: E402

SEED = 42
N = 30
src = Path(sys.argv[1] if len(sys.argv) > 1 else "results/om_live_ledger.json")
out = json.loads(src.read_text(encoding="utf-8"))


def vi_text(v):
    if isinstance(v, str):
        return v
    if isinstance(v, dict):
        for k in ("vi", "vietnamese", "translation", "text_vi", "line", "text"):
            if isinstance(v.get(k), str):
                return v[k]
    raise SystemExit("Không đọc được bản dịch trong " + str(src) + ", ví dụ một phần tử: " + repr(v)[:300])


gold = json.loads(GOLD.read_text(encoding="utf-8"))
rows = []
for p in gold:
    for b in p["bubbles"]:
        g = b["gold"]
        if b["candidate"] and g["speaker"] and b["human_verified"] and b["bubble_id"] in out:
            rows.append((p["book_title"], b, vi_text(out[b["bubble_id"]])))
print("Số dòng đã chấm (có người nói, đã người kiểm):", len(rows))

miss1 = [r for r in rows if r[1]["gold"]["listener"] and r[1]["gold"]["address_terms"]
         and find_term(r[2], r[1]["gold"]["address_terms"]) is None]
miss2 = [r for r in rows if r[1]["gold"]["listener"] and r[1]["gold"]["address_terms"] and r[1]["gold"]["self_terms"]
         and find_term(r[2], r[1]["gold"]["address_terms"]) is None
         and find_term(r[2], r[1]["gold"]["self_terms"]) is None]
rng = random.Random(SEED)
s1 = rng.sample(miss1, min(N, len(miss1)))
ids1 = {r[1]["bubble_id"] for r in s1}
miss2 = [r for r in miss2 if r[1]["bubble_id"] not in ids1]
s2 = rng.sample(miss2, min(N, len(miss2)))
print(f"Lượt 1: {len(miss1)} dòng bị chấm sai từ người nghe, bốc {len(s1)}")
print(f"Lượt 2: {len(miss2)} dòng bỏ cả hai loại đại từ, bốc {len(s2)}")


def write(path, sample, cols):
    head = ["STT", "bubble_id", "Bộ truyện", "Câu tiếng Nhật", "Người nói", "Người nghe",
            "Từ gọi người nghe chấp nhận", "Từ tự xưng chấp nhận", "Bản dịch"] + cols
    with open(path, "w", newline="", encoding="utf-8-sig") as f:
        w = csv.writer(f)
        w.writerow(head)
        for i, (book, b, line) in enumerate(sample, 1):
            g = b["gold"]
            w.writerow([i, b["bubble_id"], book, b["text_ja"], g["speaker"], g["listener"],
                        " / ".join(g["address_terms"]), " / ".join(g["self_terms"]), line] + [""] * len(cols))
    print("Đã tạo", path)


write("round1_30_lines.csv", s1, ["Tự xưng đúng? (Đ/S)", "Có gọi người nghe? (C/K)", "Nhận xét"])
write("round2_30_lines.csv", s2, ["Đọc tự nhiên? (Đ/S)", "Lý do nếu không tự nhiên"])
