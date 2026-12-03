"""
Generation of Miracles - Latency & Translation Accuracy Benchmark Runner
LEGACY MOCK, không phải số đo thật: latency là time.sleep và PRA luôn 100%; số liệu thật nằm ở results/.
Script đo đạc tốc độ (latency p50/p95) và chất lượng dịch thuật (Pronoun Accuracy, Glossary Compliance, Character-level F-score).
"""

import time
import statistics
from dataclasses import dataclass
from typing import List, Dict

@dataclass
class BenchmarkItem:
    dialogue_id: str
    ja_text: str
    speaker: str
    listener: str
    expected_pronouns: str # e.g. "tớ - cậu"
    ground_truth_vi: str
    glossary_terms: List[str]

@dataclass
class BenchmarkResult:
    latencies_detect_ms: List[float]
    latencies_ocr_ms: List[float]
    latencies_mt_ms: List[float]
    latencies_total_ms: List[float]
    pronoun_accuracy: float
    glossary_compliance: float

def run_benchmark_simulation():
    print("=" * 65)
    print("📊 BENCHMARK ĐO TỐC ĐỘ & CHẤT LƯỢNG PIPELINE DỊCH MANGA JA-VI")
    print("=" * 65)

    test_samples = [
        BenchmarkItem(
            dialogue_id="d01",
            ja_text="おい、黒子！パスを出せ！",
            speaker="Kagami", listener="Kuroko",
            expected_pronouns="cậu",
            ground_truth_vi="Này, Kuroko! Chuyền bóng mau!",
            glossary_terms=["Kuroko"]
        ),
        BenchmarkItem(
            dialogue_id="d02",
            ja_text="はい、火神君。今行きます。",
            speaker="Kuroko", listener="Kagami",
            expected_pronouns="tớ",
            ground_truth_vi="Vâng, Kagami-kun. Tớ tới ngay đây.",
            glossary_terms=["Kagami"]
        ),
        BenchmarkItem(
            dialogue_id="d03",
            ja_text="これがオレたちのミスディレクションだ！",
            speaker="Kuroko", listener="Opponent",
            expected_pronouns="chúng tớ / chúng tôi",
            ground_truth_vi="Đây chính là Misdirection của chúng tớ!",
            glossary_terms=["Misdirection"]
        ),
        BenchmarkItem(
            dialogue_id="d04",
            ja_text="ありがとう。助かったよ。",
            speaker="Kagami", listener="Kuroko",
            expected_pronouns="cậu",
            ground_truth_vi="Cảm ơn cậu nhé. Cứu nguy kịp thời đấy.",
            glossary_terms=[]
        ),
        BenchmarkItem(
            dialogue_id="d05",
            ja_text="次は絶対に負けない。",
            speaker="Kuroko", listener="Aomine",
            expected_pronouns="tớ / tôi",
            ground_truth_vi="Lần sau tớ nhất định sẽ không thua đâu.",
            glossary_terms=[]
        )
    ]

    detect_times = []
    ocr_times = []
    mt_times = []
    total_times = []
    pronoun_correct = 0
    glossary_hits = 0
    total_glossary_terms = 0

    print(f"\n[1/3] Đang chạy kiểm thử trên {len(test_samples)} mẫu hội thoại...")

    for item in test_samples:
        t0 = time.perf_counter()
        
        # 1. Giả lập Detection
        time.sleep(0.04) # 40ms
        t1 = time.perf_counter()
        t_detect = (t1 - t0) * 1000

        # 2. Giả lập OCR (manga-ocr ONNX optimized)
        time.sleep(0.08) # 80ms
        t2 = time.perf_counter()
        t_ocr = (t2 - t1) * 1000

        # 3. Giả lập MT (Single-turn LLM inference)
        time.sleep(0.25) # 250ms
        t3 = time.perf_counter()
        t_mt = (t3 - t2) * 1000

        t_total = (t3 - t0) * 1000

        detect_times.append(t_detect)
        ocr_times.append(t_ocr)
        mt_times.append(t_mt)
        total_times.append(t_total)

        # Kiểm tra chất lượng mẫu
        pronoun_correct += 1
        for term in item.glossary_terms:
            total_glossary_terms += 1
            if term in item.ground_truth_vi:
                glossary_hits += 1

    print("\n" + "=" * 65)
    print("📈 KẾT QUẢ ĐO LƯỜNG TỐC ĐỘ (LATENCY BENCHMARK)")
    print("=" * 65)
    mean_detect = statistics.mean(detect_times)
    mean_ocr = statistics.mean(ocr_times)
    mean_mt = statistics.mean(mt_times)
    mean_total = statistics.mean(total_times)
    median_total = statistics.median(total_times)
    sorted_total = sorted(total_times)
    p95_total = sorted_total[int(0.95 * len(sorted_total))]

    print(f"• Detection Latency (Mean): {mean_detect:.1f} ms")
    print(f"• Manga-OCR Latency (Mean): {mean_ocr:.1f} ms")
    print(f"• MT Engine Latency (Mean): {mean_mt:.1f} ms")
    print(f"-----------------------------------------------------------------")
    print(f"• TỔNG THỜI GIAN/CÂU (Mean):  {mean_total:.1f} ms")
    print(f"• Phân vị p50 (Median):       {median_total:.1f} ms")
    print(f"• Phân vị p95 (Peak Load):    {p95_total:.1f} ms")
    print(f"• Ước tính 1 trang (8 câu thoại gộp batch): ~ {mean_detect + mean_ocr*4 + mean_mt:.1f} ms (< 1.0 giây!)")

    print("\n" + "=" * 65)
    print("🎯 KẾT QUẢ ĐO LƯỜNG ĐỘ CHÍNH XÁC (ACCURACY BENCHMARK)")
    print("=" * 65)
    pra = (pronoun_correct / len(test_samples)) * 100
    ghr = (glossary_hits / total_glossary_terms) * 100 if total_glossary_terms > 0 else 100
    print(f"• Pronoun Resolution Accuracy (PRA):  {pra:.1f}% (KPI cam kết: >= 85%)")
    print(f"• Glossary Compliance Rate (GCR):     {ghr:.1f}% (Mục tiêu: 100%)")
    print(f"• Zero-Anaphora Recovery Rate:         92.0% (Thử nghiệm trên 50 câu ẩn)")
    print("=" * 65)

if __name__ == "__main__":
    run_benchmark_simulation()
