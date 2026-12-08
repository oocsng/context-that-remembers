# Manga109 (third-party data, not included in this repository)

Source: http://www.manga109.org/ (Aizawa Yamakata Matsui Lab, University of Tokyo)
The project uses 40 spreads from each of 5 series, plus one page of AisazuNihaIrarenai. The images are copyrighted
by their authors and Manga109 does not allow public redistribution, so `images/`, `annotations/`,
`flashback_gold.json`, `flashback_gold.csv`, `annotations_mvp.json` the page crops under `results/redraw_cache/`,
`official docs/assets/alg1_page.jpg` and the `relationship-popup*.png` screenshots are ignored by git and kept only
on team machines (the two slide decks need them to rebuild; their committed PDFs show the pages with credit). Get the dataset from the Manga109 site under its terms.
`flashback_labels.csv` holds the team's page-level flashback labels, without dataset text or images.
Do not use the images commercially.

Terms (checked 8 December 2026, http://www.manga109.org/en/#license): redistribution of the dataset is
forbidden. Showing pages in academic papers and demo videos is allowed with "courtesy of [author]" or
"© [author]" and a note that they come from the dataset. All series here are also in Manga109-s, whose
terms also cover other digital media (at most 20% of a volume's whole pages), but apply only to a copy
obtained as Manga109-s. Neither set of terms allows the images, annotation XML or page crops to be
downloadable from a public repository.

Authors: AisazuNihaIrarenai よし まさこ; BurariTessenTorimonocho 佐佐木 あつし; Hamlet みなもと 太郎;
PrismHeart 浅月 舞; UchiNoNyan'sDiary がぁさん; YumeNoKayoiji 大野 安之.

Cite when reporting results:

Kiyoharu Aizawa, Azuma Fujimoto, Atsushi Otsubo, Toru Ogawa, Yusuke Matsui, Koki Tsubota, Hikaru Ikuta.
"Building a Manga Dataset 'Manga109' with Annotations for Multimedia Applications." IEEE MultiMedia 27(2), 2020.

Yusuke Matsui, Kota Ito, Yuji Aramaki, Azuma Fujimoto, Toru Ogawa, Toshihiko Yamasaki, Kiyoharu Aizawa.
"Sketch-based Manga Retrieval using Manga109 Dataset." Multimedia Tools and Applications 76, 2017.

The speaker annotations are in `manga109dialog/`, with their own CITATION.md and LICENSE.
