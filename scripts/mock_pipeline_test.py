"""
Generation of Miracles - Pipeline Simulator (Mô phỏng 9 bước xử lý Manga Ja-Vi)
Chạy script này để xem mô phỏng luồng dữ liệu từ ảnh manga -> OCR -> Gán người nói -> Dịch ngữ cảnh Ja-Vi.
"""

import json
from dataclasses import dataclass, field
from typing import List, Dict, Optional

@dataclass
class SpeechBubble:
    id: str
    bbox: List[int] # [x, y, w, h]
    reading_order: int
    raw_text_ja: str
    speaker_id: Optional[str] = None
    listener_id: Optional[str] = None
    translated_text_vi: Optional[str] = None
    confidence: float = 1.0

@dataclass
class TranslationMemory:
    glossary: Dict[str, str] = field(default_factory=dict)
    relationships: Dict[str, Dict[str, str]] = field(default_factory=dict)

    def get_relation(self, speaker: str, listener: str) -> str:
        key = f"{speaker}->{listener}"
        return self.relationships.get(key, "bạn bè / đồng trang lứa")

def simulate_pipeline():
    print("=" * 60)
    print("🚀 GENERATION OF MIRACLES: MÔ PHỎNG LUỒNG DỊCH MANGA 9 BƯỚC")
    print("=" * 60)

    # Khởi tạo Translation Memory
    tm = TranslationMemory(
        glossary={
            "黒子": "Kuroko",
            "火神": "Kagami",
            "キセキの世代": "Thế hệ Kỳ tích",
            "ミスディレクション": "Misdirection"
        },
        relationships={
            "Kuroko->Kagami": "đồng đội thân thiết (tớ - cậu)",
            "Kagami->Kuroko": "đồng đội thân thiết (cậu - tôi/tớ)",
            "Kuroko->Akashi": "đối thủ / cựu đội trưởng (cậu - tôi)"
        }
    )

    # Bước 1 & 2: Nhận trang & OCR
    print("\n[Bước 1 & 2] Nhận trang truyện & OCR bóc tách vùng chữ:")
    raw_bubbles = [
        SpeechBubble(id="b1", bbox=[800, 100, 150, 300], reading_order=1, raw_text_ja="おい、黒子！パスを出せ！"),
        SpeechBubble(id="b2", bbox=[500, 200, 140, 250], reading_order=2, raw_text_ja="はい、火神君。今行きます。"),
        SpeechBubble(id="b3", bbox=[200, 600, 160, 280], reading_order=3, raw_text_ja="ありがとう。助かったよ。")
    ]
    for b in raw_bubbles:
        print(f"  • Bubble {b.id}: Tọa độ {b.bbox} | Tiếng Nhật: '{b.raw_text_ja}'")

    # Bước 3: Sắp xếp thứ tự đọc (Manga R->L, T->B)
    print("\n[Bước 3] Sắp xếp thứ tự đọc (Right-to-Left, Top-to-Bottom):")
    sorted_bubbles = sorted(raw_bubbles, key=lambda x: (-x.bbox[0], x.bbox[1]))
    for idx, b in enumerate(sorted_bubbles, 1):
        b.reading_order = idx
        print(f"  Thứ tự {idx}: Bubble {b.id} -> '{b.raw_text_ja}'")

    # Bước 4: Scene Understanding & Speaker Detection (Manga109Dialog SGG)
    print("\n[Bước 4] Phân tích cảnh & Gán người nói (Speaker Association):")
    speakers = {
        "b1": ("Kagami", "Kuroko"),
        "b2": ("Kuroko", "Kagami"),
        "b3": ("Kagami", "Kuroko")
    }
    for b in sorted_bubbles:
        spk, lis = speakers.get(b.id, ("Unknown", "Unknown"))
        b.speaker_id = spk
        b.listener_id = lis
        print(f"  • Bubble {b.id}: Người nói = '{spk}' ➔ Người nghe = '{lis}'")

    # Bước 5 & 6: Truy xuất TM & Dịch Ngữ cảnh
    print("\n[Bước 5 & 6] Truy xuất Bộ nhớ TM & Dịch Tiếng Việt theo Ngữ cảnh:")
    mock_llm_translations = {
        "b1": "Này, Kuroko! Chuyền bóng mau!",
        "b2": "Vâng, Kagami-kun. Tớ tới ngay đây.",
        "b3": "Cảm ơn cậu nhé. Cứu nguy kịp thời đấy."
    }

    for b in sorted_bubbles:
        relation = tm.get_relation(b.speaker_id, b.listener_id)
        trans_vi = mock_llm_translations.get(b.id, "")
        b.translated_text_vi = trans_vi
        print(f"\n  [Bubble {b.id}]")
        print(f"   - Nhật gốc: '{b.raw_text_ja}'")
        print(f"   - Ngữ cảnh quan hệ: {relation}")
        print(f"   - Dịch máy truyền thống (Google/DeepL): 'Này Kuroko! Vượt qua! / Vâng bạn Kagami, bây giờ tôi đi / Cảm ơn, đã được lưu.' (Rất thô!)")
        print(f"   - ✅ Bản dịch GoM Engine: '{trans_vi}'")

    # Bước 7 & 8: Kiểm tra độ dài & Hiển thị
    print("\n[Bước 7 & 8] Kiểm tra tràn khung (Typesetting Guardrail) & Hiển thị:")
    for b in sorted_bubbles:
        max_chars_fit = int(b.bbox[2] * b.bbox[3] / 800)
        actual_chars = len(b.translated_text_vi)
        status = "VỪA VẶN" if actual_chars <= max_chars_fit else "CẦN CO CHỮ"
        print(f"  • Bubble {b.id}: Kích thước ô ~ {max_chars_fit} ký tự | Bản dịch: {actual_chars} ký tự -> Trạng thái: {status}")

    # Bước 9: Prefetching
    print("\n[Bước 9] Nạp trước trang tiếp theo (Prefetching Trang sau...):")
    print("  • Background Worker: Đang tải & OCR sẵn Trang tiếp theo. Độ trễ lật trang = 0ms.")
    print("=" * 60)
    print("✨ QUY TRÌNH MÔ PHỎNG HOÀN TẤT THÀNH CÔNG!")

if __name__ == "__main__":
    simulate_pipeline()
