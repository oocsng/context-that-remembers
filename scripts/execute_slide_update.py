import shutil
import pptx
from pptx import Presentation
from build_updated_slides import add_tier1_2_slide_vn, add_tier1_2_slide_en, update_page_numbers

path_vn = "/Users/crocsa/Desktop/realtime-manga-translator/docs/Slide trình bày - Kiến trúc quản lý ngữ cảnh 4 tầng.pptx"
path_en = "/Users/crocsa/Desktop/realtime-manga-translator/docs/Slide trình bày (EN) - Kiến trúc quản lý ngữ cảnh 4 tầng.pptx"

# 1. Update VN Presentation
print("Processing VN Presentation...")
shutil.copy2(path_vn, path_vn + ".bak")
prs_vn = Presentation(path_vn)
if len(prs_vn.slides) == 9:
    add_tier1_2_slide_vn(prs_vn)
    update_page_numbers(prs_vn)
    prs_vn.save(path_vn)
    print("Saved updated VN PPTX! Total slides:", len(prs_vn.slides))
else:
    print(f"VN PPTX already has {len(prs_vn.slides)} slides, skipping duplicate insert.")

# 2. Update EN Presentation
print("Processing EN Presentation...")
shutil.copy2(path_en, path_en + ".bak")
prs_en = Presentation(path_en)
if len(prs_en.slides) == 9:
    add_tier1_2_slide_en(prs_en)
    update_page_numbers(prs_en)
    prs_en.save(path_en)
    print("Saved updated EN PPTX! Total slides:", len(prs_en.slides))
else:
    print(f"EN PPTX already has {len(prs_en.slides)} slides, skipping duplicate insert.")

print("Done updating PPTX presentations!")
