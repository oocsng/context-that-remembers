# Realtime Manga Translator

A real-time in-browser Japanese-to-Vietnamese manga translation system powered by a Chrome Extension and vision/language AI models.

Course project for **Computational Thinking** (Generation of Miracles - Team 2).

---

## 1. System Architecture

Real-time processing pipeline:

```
Manga Page (DOM / Canvas)
       │
       ▼ (Chrome Extension)
  Bounding Box Image Crop
       │
       ▼ (OpenCV / ComicTextDetector)
  Speech Bubble Detection (BBox)
       │
       ▼ (manga-ocr)
  Japanese Optical Character Recognition (OCR)
       │
       ▼ (LLM / Qwen2.5 / Gemini)
  Japanese-to-Vietnamese Machine Translation
       │
       ▼ (Shadow DOM Injection)
  Contextual Popover / Side-by-Side Display
```

- **Frontend**: Chrome Extension (Manifest V3), encapsulated in Shadow DOM to eliminate CSS leakage and conflicts with host manga readers.
- **Backend / AI Pipeline**:
  - Speech bubble isolation: OpenCV / ComicTextDetector.
  - Japanese OCR: `manga-ocr`.
  - Translation: Qwen2.5 (local inference) or Gemini 1.5 Flash (hybrid cloud API).

---

## 2. Quantitative Acceptance Criteria (UAT Metrics)

System performance and accuracy are evaluated automatically across 4 quantitative metrics:

| Metric | Target Threshold | Mathematical Formula | Evaluation Objective |
| :--- | :---: | :--- | :--- |
| **IoU** | $\ge 0.70$ | $\frac{\text{Area}(B_{\text{pred}} \cap B_{\text{gt}})}{\text{Area}(B_{\text{pred}} \cup B_{\text{gt}})}$ | Bubble contour bounding accuracy (OpenCV) |
| **CER** | $\le 5\%$ | $\frac{S + D + I}{N}$ | Character error rate on Japanese text (`manga-ocr`) |
| **SacreBLEU** | $\ge 35.0$ | $p_n = \frac{\text{Match}(n\text{-gram})}{\text{Total}(n\text{-gram})} \times \text{BP}$ | Translation fluency and accuracy against golden truth (LLM) |
| **Latency** | $\le 1.8\text{s}$ | $t_{\text{crop}} + t_{\text{ocr}} + t_{\text{llm}} + t_{\text{inject}}$ | End-to-end processing time per manga page |

---

## 3. Benchmark Dataset

The `dataset/` directory contains 10 standardized benchmark manga pages curated from the academic **Manga109** dataset (The University of Tokyo), designed for automated regression testing and metric evaluation:

- **10 Page Images**: `manga109_page_01.jpg` to `manga109_page_10_test.jpg` (including benchmark spread `SL-01: Aisazu ni wa Irarenai`).
- **Ground Truth Annotations**: `dataset/ground_truth_benchmark.json` containing 81 validated speech bubbles with the following schema:

```json
{
  "page_id": "MN109-02",
  "reading_direction": "RTL",
  "bubbles": [
    {
      "bubble_id": "b01",
      "reading_order": 1,
      "bbox": { "x": 708, "y": 87, "w": 63, "h": 189 },
      "ja_ocr_truth": "あたしはナナ！！ ５さい！",
      "vi_gold_trans": "Tớ là Nana!! 5 tuổi rồi!",
      "continues_in": "b02"
    }
  ]
}
```

---

## 4. Bilingual User Experience (UX Specification)

- **Contextual Popover Cues**: Preserves 100% of original manga artwork; hover triggers an overlay card with Vietnamese translation, Furigana analysis, and TTS audio (150ms debounce to prevent jitter, collision avoidance to protect character faces).
- **Side-by-Side Dual-Layer**: Split-screen mode (70% original manga, 30% Vietnamese dialogue column) with two-way synchronized hover highlighting.
- **Instant Mode Switch**: Press `T` to toggle seamlessly between raw manga, direct text overlay, and side-by-side view.
