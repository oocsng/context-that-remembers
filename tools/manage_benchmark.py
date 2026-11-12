import os
import sys
import json
import csv
import argparse
import re
from datetime import datetime

REPO_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
GT_JSON = os.path.join(REPO_ROOT, "dataset", "Manga109", "flashback_gold.json")
GT_CSV = os.path.join(REPO_ROOT, "dataset", "Manga109", "flashback_gold.csv")
ADDR_JSON = os.path.join(REPO_ROOT, "dataset", "openmantra", "address_gold.json")
ADDR_CSV = os.path.join(REPO_ROOT, "dataset", "openmantra", "address_gold.csv")

CSV_COLUMNS = [
    "page_id",
    "book_title",
    "page_index",
    "is_flashback",
    "selected_by",
    "bubble_id",
    "reading_order",
    "ja_text",
    "ja_cues",
    "time_words",
    "vi_gold_trans",
    "speaker",
    "listener",
    "pronoun_pair",
    "is_narration",
    "time",
    "human_verified",
    "annotator",
    "annotator_notes"
]

ADDR_COLUMNS = [
    "page_id", "book_title", "page_index", "bubble_id", "reading_order",
    "candidate", "candidate_reason", "text_ja", "text_en", "ja_cues",
    "speaker", "listener", "self_terms", "address_terms",
    "needs_context", "evidence_bubbles", "time",
    "human_verified", "annotator", "notes", "drafted_by",
]
LIST_SEP = "|"  # list fields (accepted terms, evidence ids) are written as a|b|c in the CSV


def _tf(value):
    """True/False/None -> TRUE/FALSE/empty cell (empty = not labelled yet)."""
    return "" if value is None else ("TRUE" if value else "FALSE")


# ---- read-only hint columns for annotators without Japanese (computed at export, ignored on import)
sys.path.insert(0, REPO_ROOT)
from src.tiers.address_cues import extract_cues  # noqa: E402

GLOSS = {
    "お姉ちゃん": "elder sister", "お姉さん": "elder sister", "姉ちゃん": "elder sister", "姉さん": "elder sister",
    "お兄ちゃん": "elder brother", "お兄さん": "elder brother", "兄ちゃん": "elder brother", "兄さん": "elder brother",
    "兄貴": "big bro (rough)", "お母さん": "mother", "母さん": "mother", "ママ": "mom",
    "お父さん": "father", "父さん": "father", "父ちゃん": "dad", "パパ": "dad",
    "おばあちゃん": "grandma", "おじいちゃん": "grandpa",
    "先生": "teacher/doctor", "先輩": "senior (school/work)", "部長": "department head",
    "社長": "company president", "課長": "section chief", "校長": "school principal",
    "俺": "I (rough male)", "オレ": "I (rough male)", "おれ": "I (rough male)", "僕": "I (boyish)", "ぼく": "I (boyish)",
    "私": "I (neutral/polite)", "わたし": "I (neutral/polite)", "あたし": "I (girlish)", "アタシ": "I (girlish)",
    "わし": "I (old man)", "拙者": "I (samurai, archaic)",
    "お前": "you (rough)", "おまえ": "you (rough)", "あなた": "you (polite, or wife to husband)",
    "あんた": "you (casual)", "君": "you (to a junior)", "きみ": "you (to a junior)",
    "貴様": "you (hostile)", "てめえ": "you (very hostile)", "テメエ": "you (very hostile)",
}
HONORIFIC = {"さん": "polite", "くん": "boy/junior", "君": "boy/junior", "ちゃん": "cute/close",
             "様": "very formal", "さま": "very formal", "先輩": "senior", "先生": "teacher"}
TIME_GLOSS = [  # (regex, meaning); present-time words matter for leaving a flashback
    (r"[0-9０-９一二三四五六七八九十百]+年前", "years ago"), (r"数年前|多年前", "a few years ago"),
    (r"昔|むかし", "long ago"), (r"あの頃|あのころ", "back then"), (r"当時", "at that time"),
    (r"思い出", "memory"), (r"その日|あの日", "that day"), (r"子供の頃|子どもの頃|小さい頃|幼い頃", "as a child"),
    (r"かつて", "once, formerly"), (r"現在|現代", "now (present)"), (r"そして今|今では|今や", "and now"),
    (r"あれから", "since then"),
]
_NAME_HONORIFIC = re.compile(r"(\w+?)(さん|くん|君|ちゃん|様|さま|先輩|先生)(?=[、，。！!？?…\sはがをにのもとへ]|$)")


def ja_cues(text):
    """Plain-English list of the Japanese address signals in one line."""
    c = extract_cues(text or "")
    out = [f"{w} = {GLOSS.get(w, w)}" for w in c.kinship + c.titles]
    out += [f"{m.group(0)} = name + {HONORIFIC[m.group(2)]}" for m in _NAME_HONORIFIC.finditer(text or "")
            if m.group(0) not in GLOSS]  # kinship words like お姉ちゃん also end in an honorific
    out += [f"{w} = {GLOSS.get(w, w)}" for w in c.self_terms + c.second_person]
    if c.keigo:
        out.append("polite speech (desu/masu)")
    if c.rough:
        out.append("rough speech")
    out += [f"{v} voice" for v in c.role_voice if v != "rough-male"]
    return "; ".join(dict.fromkeys(out))


def time_words(text):
    found = []
    for pattern, meaning in TIME_GLOSS:
        found += [f"{m.group(0)} = {meaning}" for m in re.finditer(pattern, text or "")]
    return "; ".join(dict.fromkeys(found))


def _parse_tf(cell):
    cell = (cell or "").strip().upper()
    if not cell:
        return None
    return cell in ("TRUE", "1", "YES", "X")

def export_json_to_csv(json_path=GT_JSON, csv_path=GT_CSV):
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
        is_fb = page.get('is_flashback')
        page_meta = page.get('annotation_metadata', {})
        page_annotator = page_meta.get('annotator', '')
        
        for b in page.get('bubbles', []):
            pronoun_info = b.get('pronoun_ground_truth', {})
            rows.append({
                "page_id": p_id,
                "book_title": book,
                "page_index": p_idx,
                "is_flashback": _tf(is_fb),
                "selected_by": page.get('selected_by', ''),
                "bubble_id": b.get('bubble_id', ''),
                "reading_order": b.get('reading_order', 1),
                "ja_text": b.get('ja_text', '').replace('\n', ' \\n '),
                "ja_cues": ja_cues(b.get('ja_text', '')),
                "time_words": time_words(b.get('ja_text', '')),
                "vi_gold_trans": b.get('vi_gold_trans', ''),
                "speaker": pronoun_info.get('speaker', ''),
                "listener": pronoun_info.get('listener', ''),
                "pronoun_pair": pronoun_info.get('pronoun_pair', ''),
                "is_narration": _tf(b.get('is_narration')),
                "time": b.get('time', ''),
                "human_verified": "TRUE" if b.get('human_verified', False) else "FALSE",
                "annotator": page_annotator,
                "annotator_notes": b.get('annotator_notes', '')
            })
            
    with open(csv_path, 'w', encoding='utf-8-sig', newline='') as f:
        writer = csv.DictWriter(f, fieldnames=CSV_COLUMNS)
        writer.writeheader()
        writer.writerows(rows)
        
    print(f"[Exported] {json_path} -> {csv_path} ({len(rows)} dialogue rows across {len(data)} pages)")

def import_csv_to_json(csv_path=GT_CSV, json_path=GT_JSON):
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
                if (row.get('is_flashback') or '').strip():  # a page label typed on any one of its rows counts
                    page['is_flashback'] = _parse_tf(row['is_flashback'])
                if 'is_narration' in row:
                    b['is_narration'] = _parse_tf(row['is_narration'])
                if 'time' in row:
                    b['time'] = row['time'].strip().lower()
                if row.get('vi_gold_trans') is not None:
                    b['vi_gold_trans'] = row['vi_gold_trans'].strip()
                
                b['pronoun_ground_truth'] = {
                    "speaker": row.get('speaker', '').strip(),
                    "listener": row.get('listener', '').strip(),
                    "pronoun_pair": row.get('pronoun_pair', '').strip()
                }
                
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
    if not os.path.exists(GT_JSON):
        print(f"[Error] File not found: {GT_JSON}")
        return
        
    with open(GT_JSON, 'r', encoding='utf-8') as f:
        data = json.load(f)
        
    total_p = len(data)
    norm_p = sum(1 for p in data if p.get('is_flashback') is False)
    fb_p = sum(1 for p in data if p.get('is_flashback') is True)
    total_b = sum(len(p.get('bubbles', [])) for p in data)
    verified_b = sum(1 for p in data for b in p.get('bubbles', []) if b.get('human_verified', False))
    verified_p = sum(1 for p in data if p.get('annotation_metadata', {}).get('status') == 'verified')
    in_prog_p = sum(1 for p in data if p.get('annotation_metadata', {}).get('status') == 'in_progress')
    has_pronoun = sum(1 for p in data for b in p.get('bubbles', []) if b.get('pronoun_ground_truth', {}).get('pronoun_pair'))
    
    print(f"\n=== Flashback Gold Set Status ({total_p} pages) ===")
    print(f"Total Pages: {total_p} (Normal: {norm_p}, Flashback: {fb_p}, Unlabelled: {total_p - norm_p - fb_p})")
    print(f"Page Verification: Verified: {verified_p}, In Progress: {in_prog_p}, Pending: {total_p - verified_p - in_prog_p}")
    print(f"Total Dialogue Bubbles: {total_b}")
    pct_v = (verified_b / total_b * 100) if total_b else 0
    pct_p = (has_pronoun / total_b * 100) if total_b else 0
    print(f"Human-Verified Bubbles: {verified_b} / {total_b} ({pct_v:.1f}%)")
    print(f"Annotated Pronoun Pairs: {has_pronoun} / {total_b} ({pct_p:.1f}%)")

def export_address_csv(json_path=ADDR_JSON, csv_path=ADDR_CSV):
    with open(json_path, 'r', encoding='utf-8') as f:
        pages = json.load(f)
    rows = []
    for page in pages:
        for b in page['bubbles']:
            g = b['gold']
            rows.append({
                "page_id": page['page_id'], "book_title": page['book_title'],
                "page_index": page['page_index'], "bubble_id": b['bubble_id'],
                "reading_order": b['reading_order'], "candidate": _tf(b['candidate']),
                "candidate_reason": LIST_SEP.join(b['candidate_reason']),
                "text_ja": b['text_ja'].replace('\n', ' \\n '),
                "text_en": b['text_en'].replace('\n', ' \\n '),
                "ja_cues": ja_cues(b['text_ja']),
                "speaker": g['speaker'], "listener": g['listener'],
                "self_terms": LIST_SEP.join(g['self_terms']),
                "address_terms": LIST_SEP.join(g['address_terms']),
                "needs_context": _tf(g['needs_context']),
                "evidence_bubbles": LIST_SEP.join(g['evidence_bubbles']),
                "time": g['time'], "human_verified": _tf(b['human_verified']),
                "annotator": b['annotator'], "notes": b['notes'],
                "drafted_by": b.get('drafted_by', ''),
            })
    with open(csv_path, 'w', encoding='utf-8-sig', newline='') as f:
        writer = csv.DictWriter(f, fieldnames=ADDR_COLUMNS)
        writer.writeheader()
        writer.writerows(rows)
    print(f"[Exported] {json_path} -> {csv_path} ({len(rows)} boxes across {len(pages)} pages)")


def import_address_csv(csv_path=ADDR_CSV, json_path=ADDR_JSON):
    with open(csv_path, 'r', encoding='utf-8-sig') as f:
        lookup = {r['bubble_id'].strip(): r for r in csv.DictReader(f)}
    with open(json_path, 'r', encoding='utf-8') as f:
        pages = json.load(f)
    split = lambda cell: [x.strip() for x in (cell or "").split(LIST_SEP) if x.strip()]
    updated = 0
    for page in pages:
        for b in page['bubbles']:
            row = lookup.get(b['bubble_id'])
            if row is None:
                continue
            b['gold'] = {
                "speaker": row['speaker'].strip(), "listener": row['listener'].strip(),
                "self_terms": split(row['self_terms']), "address_terms": split(row['address_terms']),
                "needs_context": _parse_tf(row['needs_context']),
                "evidence_bubbles": split(row['evidence_bubbles']),
                "time": row['time'].strip().lower(),
            }
            b['human_verified'] = bool(_parse_tf(row['human_verified']))
            b['annotator'] = row['annotator'].strip()
            b['notes'] = row['notes'].strip()
            b['drafted_by'] = (row.get('drafted_by') or '').strip()
            updated += 1
    with open(json_path, 'w', encoding='utf-8') as f:
        json.dump(pages, f, ensure_ascii=False, indent=2)
    print(f"[Imported] {csv_path} -> {json_path} ({updated} boxes)")


def address_status():
    with open(ADDR_JSON, 'r', encoding='utf-8') as f:
        pages = json.load(f)
    boxes = [b for p in pages for b in p['bubbles']]
    cand = [b for b in boxes if b['candidate']]
    labelled = [b for b in cand if b['gold']['address_terms']]
    verified = [b for b in cand if b['human_verified']]
    drafted = [b for b in cand if b.get('drafted_by')]
    print(f"\n=== Address Gold Set Status ({len(pages)} pages, {len(boxes)} boxes) ===")
    print(f"Candidates: {len(cand)} | with address terms: {len(labelled)} | AI-drafted: {len(drafted)} | human-verified: {len(verified)}")


def main():
    parser = argparse.ArgumentParser(description="Manga Benchmark Manual Annotation & CSV Sync Tool")
    parser.add_argument("--export-csv", action="store_true", help="Export benchmark JSON file to CSV for manual editing in Excel/Google Sheets")
    parser.add_argument("--import-csv", action="store_true", help="Import edited CSV file back into benchmark JSON file")
    parser.add_argument("--status", action="store_true", help="Display annotation progress status")
    parser.add_argument("--set", choices=["flashback", "address"], default="flashback",
                        help="flashback = flashback_gold.json (Manga109), address = address_gold.json (OpenMantra)")
    
    args = parser.parse_args()
    
    if args.set == "address":
        if args.export_csv:
            export_address_csv()
        elif args.import_csv:
            import_address_csv()
        elif args.status:
            address_status()
        else:
            parser.print_help()
    elif args.export_csv:
        export_json_to_csv()
    elif args.import_csv:
        import_csv_to_json()
    elif args.status:
        display_status()
    else:
        parser.print_help()

if __name__ == "__main__":
    main()
