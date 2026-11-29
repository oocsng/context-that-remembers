
import sys, json, dataclasses
sys.path.insert(0, r"d:/vsc projects/Tu Duy Tinh Toan/Github Repo (Local ver)")
from pathlib import Path
from src.web.series import build_registry, IMG_DIR
from src.chapter import ChapterRunner
from src.tiers.address_cues import extract_cues, address_terms
reg = build_registry(Path(sys.argv[1]))
res = {"img_dir": str(IMG_DIR)}
for mode in ["seed", "noseed"]:
    r = ChapterRunner(annotations_path=reg["tojime_no_siora"].path, image_dir=IMG_DIR)
    if mode == "noseed":
        r.data["relations"] = []; r.drpg.edges = {}
    pages = []
    for i, pid in enumerate(r.sequence[:5]):
        pg = r.page_by_id[pid]
        known = [n.name_ja for n in r.drpg.nodes.values() if n.name_ja]
        before = {f"{k[0]}>{k[1]}": [e.self_pronoun, e.target_pronoun, e.source, e.confidence, list(e.ja_terms)] for k, e in r.drpg.edges.items()}
        pr = r.process_page(pid)
        after = {f"{k[0]}>{k[1]}": [e.self_pronoun, e.target_pronoun, e.source, e.confidence, list(e.ja_terms), e.evidence[-2:]] for k, e in r.drpg.edges.items()}
        bs = []
        for b in pg.bubbles:
            c = extract_cues(b.text_ja, known)
            d = next(x for x in pr.decisions if x.bubble_id == b.bubble_id)
            sa = next(x for x in pr.speakers if x.bubble_id == b.bubble_id)
            bs.append(dict(id=b.bubble_id[-2:], bbox=[b.x, b.y, b.w, b.h], ja=b.text_ja, vi_gold=b.text_vi_gold, spk=sa.speaker, adr=sa.addressee, sconf=sa.confidence, ssrc=sa.source, hints=sa.yakuwarigo_hints,
              cues={k: v for k, v in dataclasses.asdict(c).items() if v}, terms=address_terms(c), pair=d.pair, src=d.source, conf=round(d.confidence, 2), rev=d.needs_review, ev=d.evidence))
        g = pr.gutter
        pages.append(dict(n=i+1, pid=pid, img=pg.image_file, size=pg.image_size, order=[o[-2:] for o in pr.order], tau=pr.tau, scene=pr.scene_label,
            gutter=dict(ring=round(g.ring_dark_ratio, 3), gut=round(g.gutter_dark_ratio, 3), flag=g.flashback_flag, cues=g.time_cues),
            events=[e for e in pr.events], bubbles=bs, before=before if i in (2,3,4) else None, after=after if i in (2,3,4) else None))
    res[mode] = pages
print(json.dumps(res, ensure_ascii=False, default=str))
