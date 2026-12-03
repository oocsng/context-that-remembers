"""
Dựng dataset/Manga109/annotations_mvp.json từ dataset/Manga109/flashback_gold.json,
bổ sung nhãn thủ công của nhóm cho MVP:
  - speaker / addressee / độ tin cậy cho từng bóng thoại (thay thế đầu ra mô hình Tier 2 ở mức mô phỏng)
  - sổ thực thể (hồ sơ nhân vật) và quan hệ seed cho DRPG (Tier 3)
  - glossary Ja-Vi
  - nhãn thật is_flashback_truth (chỉ dùng để ĐÁNH GIÁ, pipeline không được đọc)

LEGACY: nhãn SPEAKERS bên dưới viết cho các trang MN109-01..10; flashback_gold.json hiện tại có mã trang khác nên script báo KeyError.
annotations_mvp.json đã commit sẵn, không cần chạy lại.

Chạy:  python3 scripts/build_annotations.py
"""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
GT_PATH = ROOT / "dataset" / "Manga109" / "flashback_gold.json"
OUT_PATH = ROOT / "dataset" / "Manga109" / "annotations_mvp.json"

# (speaker, addressee, confidence) gán tay theo nội dung truyện Uchi no Nyan's Diary + SL-01.
# Confidence thấp (0.5–0.6) cho các bóng thoại mờ nghĩa ("...", "!").
SPEAKERS = {
    "MN109-01": {"b01": ("narrator", None, 0.9), "b02": ("gaasan", None, 0.9)},
    "MN109-02": {
        "b01": ("nana", None, 0.9), "b02": ("nana", None, 0.9), "b03": ("nana", None, 0.85),
        "b04": ("nana", None, 0.6), "b05": ("sen", None, 0.5), "b06": ("nana", None, 0.5),
        "b07": ("gaasan", None, 0.9), "b08": ("nana", "sen", 0.8), "b09": ("gaasan", None, 0.9),
        "b10": ("sen", "nana", 0.7), "b11": ("narrator", None, 0.8), "b12": ("nana", None, 0.8),
        "b13": ("sen", None, 0.5),
    },
    "MN109-03": {
        "b01": ("nana", None, 0.8), "b02": ("nana", None, 0.7), "b03": ("nana", None, 0.8),
        "b04": ("sen", "nana", 0.9), "b05": ("nana", None, 0.6), "b06": ("sen", None, 0.8),
        "b07": ("sen", None, 0.85), "b08": ("sen", None, 0.8), "b09": ("sen", None, 0.8),
        "b10": ("nana", "sen", 0.7), "b11": ("sen", "nana", 0.9), "b12": ("sen", None, 0.7),
    },
    "MN109-04": {
        "b01": ("nana", None, 0.85), "b02": ("nana", None, 0.8), "b03": ("nana", None, 0.85),
        "b04": ("narrator", None, 0.85), "b05": ("nana", None, 0.8), "b06": ("nana", None, 0.6),
        "b07": ("nana", None, 0.6), "b08": ("narrator", None, 0.9), "b09": ("narrator", None, 0.9),
        "b10": ("nana", None, 0.8), "b11": ("nana", None, 0.6), "b12": ("nana", None, 0.8),
        "b13": ("nana", None, 0.85), "b14": ("purin", "nana", 0.8),
    },
    "MN109-05": {
        "b01": ("nana", None, 0.8), "b02": ("sen", "nana", 0.85), "b03": ("sen", "nana", 0.9),
        "b04": ("nana", "sen", 0.5), "b05": ("sen", None, 0.8), "b06": ("sen", None, 0.8),
        "b07": ("sen", None, 0.8), "b08": ("sen", None, 0.8), "b09": ("nana", "sen", 0.6),
        "b10": ("nana", None, 0.8), "b11": ("nana", "sen", 0.85), "b12": ("narrator", None, 0.9),
        "b13": ("sen", None, 0.5),
    },
    "MN109-06": {
        "b01": ("narrator", None, 0.9), "b02": ("nora_boss", None, 0.85),
        "b03": ("nora_boss", None, 0.8), "b04": ("gaasan", None, 0.9),
        "b05": ("nora_boss", None, 0.85), "b06": ("stray_cats", "nora_boss", 0.7),
        "b07": ("stray_cats", None, 0.7), "b08": ("nora_boss", None, 0.5),
        "b09": ("stray_cats", None, 0.7),
    },
    "MN109-07": {
        "b01": ("sen", "nora_boss", 0.7), "b02": ("nora_boss", "sen", 0.8),
        "b03": ("sen", None, 0.8), "b04": ("sen", None, 0.8), "b05": ("sen", None, 0.7),
        "b06": ("nora_boss", None, 0.6), "b07": ("sen", None, 0.6),
        "b08": ("narrator", None, 0.85), "b09": ("nora_boss", None, 0.7),
    },
    "MN109-08": {
        "b01": ("nora_boss", None, 0.85), "b02": ("nora_boss", "sen", 0.8),
        "b03": ("nora_boss", None, 0.85), "b04": ("nora_boss", None, 0.85),
        "b05": ("nora_boss", None, 0.8), "b06": ("narrator", None, 0.85),
    },
    # SL-01 (series khác): 2 thực thể lạ, chỉ tạo hồ sơ tạm khi chạy pipeline —
    # cố tình KHÔNG khai báo trong sổ thực thể seed để demo chính sách "nhân vật lạ".
    "SL-01": {"b01": ("girl", "boy", 0.5), "b02": ("boy", "girl", 0.5)},
    "MN109-10": {"b01": ("narrator", None, 0.9)},
}

FLASHBACK_TRUTH = {"MN109-06", "MN109-07", "MN109-08"}

ENTITIES = [
    {
        "id": "narrator", "name_ja": None, "name_vi": "Dẫn chuyện", "gender": None,
        "age_group": None, "self_ref_ja": None, "self_ref_vi": None,
        "voice": "trung tính, kể chuyện", "provisional": False,
    },
    {
        "id": "nana", "name_ja": "ナナ", "name_vi": "Nana", "gender": "F",
        "age_group": "trẻ con (5 tuổi)", "self_ref_ja": "あたし", "self_ref_vi": "tớ",
        "voice": "hồn nhiên, tự phong thợ săn, năng động",
        "provisional": False,
    },
    {
        "id": "sen", "name_ja": "ご主人さま", "name_vi": "sen (chủ nuôi)", "gender": None,
        "age_group": "người lớn", "self_ref_ja": None, "self_ref_vi": None,
        "voice": "lo lắng, dễ hoảng, hay cáu với Nana", "provisional": False,
    },
    {
        "id": "nora_boss", "name_ja": "ノラボス", "name_vi": "Nora Boss", "gender": "M",
        "age_group": "trưởng thành", "self_ref_ja": "俺", "self_ref_vi": "ta",
        "voice": "gằn, kiêu ngạo, mèo hoang cô độc", "provisional": False,
    },
    {
        "id": "stray_cats", "name_ja": "群れの猫", "name_vi": "bầy mèo hoang", "gender": None,
        "age_group": None, "self_ref_ja": None, "self_ref_vi": "bọn em",
        "voice": "đông đảo, kính trọng Nora Boss", "provisional": False,
    },
    {
        "id": "purin", "name_ja": "プリン", "name_vi": "Purin", "gender": None,
        "age_group": "trẻ con (1 tuổi)", "self_ref_ja": None, "self_ref_vi": "em",
        "voice": "đệ tử ngưỡng mộ Nana", "provisional": False,
    },
    {
        "id": "gaasan", "name_ja": "がぁさん", "name_vi": "Gaasan (tác giả)", "gender": None,
        "age_group": "người lớn", "self_ref_ja": None, "self_ref_vi": None,
        "voice": "tám về mèo, thân thiện — lời dẫn meta", "provisional": False,
    },
]

# Cạnh seed cho DRPG: speaker -> addressee với bộ thuộc tính ngữ dụng (Bảng 4 proposal).
RELATIONS = [
    {"speaker": "nana", "addressee": "sen", "self": "tớ", "target": "sen ơi",
     "third_person_ref": "sen", "politeness": "thân mật, kính yêu chủ nuôi",
     "note": "Nana xưng tên+ơi với chủ"},
    {"speaker": "sen", "addressee": "nana", "self": "tao", "target": "mày",
     "third_person_ref": "con Nana / nó", "politeness": "thân mật, hay hoảng/cáu",
     "note": "chủ yếu dùng khi cáu; bình thường có thể chỉ gọi tên"},
    {"speaker": "nana", "addressee": "purin", "self": "chị", "target": "em Purin",
     "third_person_ref": "đệ tử của tớ", "politeness": "sư trò thân tình", "note": None},
    {"speaker": "purin", "addressee": "nana", "self": "em", "target": "chị Nana",
     "third_person_ref": "chị vợ đầu", "politeness": "ngưỡng mộ sư phụ", "note": None},
    {"speaker": "nora_boss", "addressee": "sen", "self": "ta", "target": "loài người",
     "third_person_ref": "bọn người", "politeness": "khinh thị, giữ khoảng cách",
     "note": "trạng thái trong arc hồi tưởng"},
    {"speaker": "nora_boss", "addressee": "stray_cats", "self": "ta", "target": "lũ nhóc",
     "third_person_ref": "lũ mèo con", "politeness": "trên dưới, kiêu ngạo", "note": None},
    {"speaker": "stray_cats", "addressee": "nora_boss", "self": "bọn em",
     "target": "Nora Boss đại ca", "third_person_ref": "đại ca",
     "politeness": "kính trọng, nể sợ", "note": None},
]

GLOSSARY = {
    "ナナ": "Nana", "ノラボス": "Nora Boss", "ご主人さま": "sen", "プリン": "Purin",
    "がぁさん": "Gaasan", "トカゲ": "thằn lằn", "ヤモリ": "thạch sùng", "ネズミ": "chuột",
}

# Thứ tự đọc chapter demo: 8 trang Nyan's Diary -> 2 trang đối chứng series khác.
SEQUENCE = ["MN109-01", "MN109-02", "MN109-03", "MN109-04", "MN109-05",
            "MN109-06", "MN109-07", "MN109-08", "SL-01", "MN109-10"]


def main() -> None:
    gt = json.loads(GT_PATH.read_text(encoding="utf-8"))
    pages = []
    for page in gt:
        speakers = SPEAKERS[page["page_id"]]
        bubbles = []
        for b in page["bubbles"]:
            spk, adr, conf = speakers[b["bubble_id"]]
            bubbles.append({
                "bubble_id": b["bubble_id"],
                "reading_order_truth": b["reading_order"],
                "bbox": b["bbox"],
                "ja": b["ja_ocr_truth"],
                "vi_gold": b["vi_gold_trans"],
                "speaker": spk,
                "addressee": adr,
                "speaker_confidence": conf,
            })
        pages.append({
            "page_id": page["page_id"],
            "source_title": page["source_title"],
            "image_file": page["image_file"],
            "image_size": page["image_size"],
            "reading_direction": page["reading_direction"],
            "is_flashback_truth": page["page_id"] in FLASHBACK_TRUTH,
            "bubbles": bubbles,
        })

    out = {
        "chapter_id": "mvp_demo_v1",
        "sequence": SEQUENCE,
        "entities": ENTITIES,
        "relations": RELATIONS,
        "glossary": GLOSSARY,
        "pages": pages,
        "_ghi_chu": (
            "Nhãn speaker/addressee gán tay bởi nhóm (thay thế mô hình Tier 2 ở mức MVP); "
            "is_flashback_truth CHỈ dùng đánh giá — pipeline không đọc. "
            "girl/boy (SL-01) cố tình không seed để demo chính sách nhân vật lạ."
        ),
    }
    OUT_PATH.write_text(json.dumps(out, ensure_ascii=False, indent=2), encoding="utf-8")
    n_bubbles = sum(len(p["bubbles"]) for p in pages)
    print(f"OK -> {OUT_PATH} ({len(pages)} trang, {n_bubbles} bóng thoại)")


if __name__ == "__main__":
    main()
