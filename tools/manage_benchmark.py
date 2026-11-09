import os
import sys
import json
import csv
import argparse
from datetime import datetime

REPO_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
GT_JSON = os.path.join(REPO_ROOT, "dataset", "ground_truth_benchmark.json")
GT_CSV = os.path.join(REPO_ROOT, "dataset", "ground_truth_benchmark.csv")
FB_JSON = os.path.join(REPO_ROOT, "dataset_flashback", "flashback_benchmark.json")
FB_CSV = os.path.join(REPO_ROOT, "dataset_flashback", "flashback_benchmark.csv")

CSV_COLUMNS = [
    "page_id",
    "book_title",
    "page_index",
    "is_flashback",
    "bubble_id",
    "reading_order",
    "ja_text",
    "vi_gold_trans",
    "speaker",
    "listener",
    "pronoun_pair",
    "human_verified",
    "annotator",
    "annotator_notes"
]

def export_json_to_csv(json_path, csv_path):
    if not os.path.exists(json_path):
        print(f"[Error] File not found: {json_path}")
        return
        
    with open(json_path, 'r', encoding='utf-8') as f:
        data = json.load(f)
        
    rows = []
    for page in data:
        p_id = page['page_id']
        book = page['book_title']
        p_idx = page['page_index']
        is_fb = page.get('is_flashback', False)
        page_meta = page.get('annotation_metadata', {})
        page_annotator = page_meta.get('annotator', '')
        
        for b in page.get('bubbles', []):
            pronoun_info = b.get('pronoun_ground_truth', {})
            rows.append({
                "page_id": p_id,
                "book_title": book,
                "page_index": p_idx,
                "is_flashback": "TRUE" if is_fb else "FALSE",
                "bubble_id": b.get('bubble_id', ''),
                "reading_order": b.get('reading_order', 1),
                "ja_text": b.get('ja_text', '').replace('\n', ' \\n '),
                "vi_gold_trans": b.get('vi_gold_trans', ''),
                "speaker": pronoun_info.get('speaker', ''),
                "listener": pronoun_info.get('listener', ''),
                "pronoun_pair": pronoun_info.get('pronoun_pair', ''),
                "human_verified": "TRUE" if b.get('human_verified', False) else "FALSE",
                "annotator": page_annotator,
                "annotator_notes": b.get('annotator_notes', '')
            })
            
    with open(csv_path, 'w', encoding='utf-8-sig', newline='') as f:
        writer = csv.DictWriter(f, fieldnames=CSV_COLUMNS)
        writer.writeheader()
        writer.writerows(rows)
        
    print(f"[Exported] {json_path} -> {csv_path} ({len(rows)} dialogue rows)")

def import_csv_to_json(csv_path, json_path):
    if not os.path.exists(csv_path):
        print(f"[Error] File not found: {csv_path}")
        return
    if not os.path.exists(json_path):
        print(f"[Error] Target JSON not found: {json_path}")
        return
        
    with open(csv_path, 'r', encoding='utf-8-sig') as f:
        reader = csv.DictReader(f)
        csv_rows = list(reader)
        
    # Index by (page_id, bubble_id)
    lookup = {}
    for r in csv_rows:
        key = (r['page_id'].strip(), r['bubble_id'].strip())
        lookup[key] = r
        
    with open(json_path, 'r', encoding='utf-8') as f:
        pages = json.load(f)
        
    updated_bubbles = 0
    verified_bubbles = 0
    
    for page in pages:
        p_id = page['page_id']
        page_annotators = set()
        page_all_verified = True
        
        for b in page.get('bubbles', []):
            b_id = b.get('bubble_id', '')
            key = (p_id, b_id)
            if key in lookup:
                row = lookup[key]
                # Update text if changed
                if row.get('vi_gold_trans') is not None:
                    b['vi_gold_trans'] = row['vi_gold_trans'].strip()
                
                # Pronouns
                b['pronoun_ground_truth'] = {
                    "speaker": row.get('speaker', '').strip(),
                    "listener": row.get('listener', '').strip(),
                    "pronoun_pair": row.get('pronoun_pair', '').strip()
                }
                
                # Verified flag
                is_v = row.get('human_verified', '').strip().upper() in ['TRUE', '1', 'YES', 'X']
                b['human_verified'] = is_v
                if is_v:
                    verified_bubbles += 1
                else:
                    page_all_verified = False
                    
                b['annotator_notes'] = row.get('annotator_notes', '').strip()
                
                ann = row.get('annotator', '').strip()
                if ann:
                    page_annotators.add(ann)
                updated_bubbles += 1
            else:
                page_all_verified = False
                
        # Update page metadata
        meta = page.setdefault('annotation_metadata', {})
        if page_annotators:
            meta['annotator'] = ", ".join(sorted(page_annotators))
        if page_all_verified and len(page.get('bubbles', [])) > 0:
            meta['status'] = 'verified'
            meta['verified_at'] = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        elif any(b.get('human_verified') for b in page.get('bubbles', [])):
            meta['status'] = 'in_progress'
        else:
            meta['status'] = 'pending_human_review'
            
    with open(json_path, 'w', encoding='utf-8') as f:
        json.dump(pages, f, ensure_ascii=False, indent=2)
        
    print(f"[Imported] {csv_path} -> {json_path}")
    print(f"  - Synchronized {updated_bubbles} bubbles ({verified_bubbles} verified)")

def display_status():
    for name, path in [("Baseline Dataset", GT_JSON), ("Flashback Dataset", FB_JSON)]:
        if not os.path.exists(path):
            continue
        with open(path, 'r', encoding='utf-8') as f:
            data = json.load(f)
        total_p = len(data)
        total_b = sum(len(p.get('bubbles', [])) for p in data)
        verified_b = sum(1 for p in data for b in p.get('bubbles', []) if b.get('human_verified', False))
        verified_p = sum(1 for p in data if p.get('annotation_metadata', {}).get('status') == 'verified')
        in_prog_p = sum(1 for p in data if p.get('annotation_metadata', {}).get('status') == 'in_progress')
        has_pronoun = sum(1 for p in data for b in p.get('bubbles', []) if b.get('pronoun_ground_truth', {}).get('pronoun_pair'))
        
        print(f"\n=== {name} Status ===")
        print(f"Total Pages: {total_p} (Verified: {verified_p}, In Progress: {in_prog_p}, Pending: {total_p - verified_p - in_prog_p})")
        print(f"Total Dialogue Bubbles: {total_b}")
        print(f"Human-Verified Bubbles: {verified_b} / {total_b} ({verified_b/total_b*100:.1f}%)")
        print(f"Annotated Pronoun Pairs: {has_pronoun} / {total_b} ({has_pronoun/total_b*100:.1f}%)")

def main():
    parser = argparse.ArgumentParser(description="Manga Benchmark Manual Annotation & CSV Sync Tool")
    parser.add_argument("--export-csv", action="store_true", help="Export benchmark JSON files to CSV for manual editing in Excel/Google Sheets")
    parser.add_argument("--import-csv", action="store_true", help="Import edited CSV files back into benchmark JSON files")
    parser.add_argument("--status", action="store_true", help="Display annotation progress status")
    
    args = parser.parse_args()
    
    if args.export_csv:
        export_json_to_csv(GT_JSON, GT_CSV)
        export_json_to_csv(FB_JSON, FB_CSV)
    elif args.import_csv:
        import_csv_to_json(GT_CSV, GT_JSON)
        import_csv_to_json(FB_CSV, FB_JSON)
    elif args.status:
        display_status()
    else:
        parser.print_help()

if __name__ == "__main__":
    main()
