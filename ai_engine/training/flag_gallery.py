"""Build an HTML gallery of the flagged annotations for a person to decide on. Labels are only read.

  python -m training.flag_gallery       # run from ai_engine/

Each entry shows the image kept in dataset v2 and the publisher copies whose classes disagree with it.
Outputs reports/v2/flag_review/index.html (self-contained) and decisions.csv (never overwritten).
"""
import base64
import collections
import csv
import html

import cv2

from training.build_combined import FIGSHARE, KAGGLE, MANIFEST
from training.common import ROOT, parse_label
from training.validate_dataset import label_path

OUT = ROOT / "reports" / "v2" / "flag_review"
ROOTS = {"sesame_cc0": KAGGLE, "figshare_sesame": FIGSHARE}
SIZE, MAX_COPIES = 300, 8
EXTRA = [("figshare_sesame", "IMG20230423064533_jpg.rf.1cc8d12ab0439edd2a10b944d86a77e3",
          "Test image 11: the central plant is labelled weed but looks like flowering sesame")]


def tile(path, caption):
    im = cv2.resize(cv2.imread(str(path)), (SIZE, SIZE), interpolation=cv2.INTER_AREA)
    boxes, _ = parse_label(label_path(path), 2)
    for c, x, y, w, h in boxes:
        cv2.rectangle(im, (int((x - w / 2) * SIZE), int((y - h / 2) * SIZE)),
                      (int((x + w / 2) * SIZE), int((y + h / 2) * SIZE)), (0, 200, 0) if c == 0 else (0, 0, 255), 2)
    data = base64.b64encode(cv2.imencode(".jpg", im, [cv2.IMWRITE_JPEG_QUALITY, 80])[1]).decode()
    names = ", ".join("crop" if b[0] == 0 else "weed" for b in boxes) or "no boxes"
    return (f'<figure><img src="data:image/jpeg;base64,{data}" alt="{html.escape(caption)}">'
            f'<figcaption>{html.escape(caption)}<br>{names}</figcaption></figure>')


def classes(row):
    return int(row["crop_boxes"]) > 0, int(row["weed_boxes"]) > 0


def main():
    with open(MANIFEST, newline="", encoding="utf-8") as f:
        rows = list(csv.DictReader(f))
    with open(ROOT / "data" / "versions" / "v2_annotation_review.csv", newline="", encoding="utf-8") as f:
        flags = list(csv.DictReader(f))
    by_key = {(r["source"], r["file"]): r for r in rows}
    copies = collections.defaultdict(list)
    for r in rows:
        if r["status"] != "keep" and r["duplicate_of"]:
            copies[(r["source"], r["duplicate_of"])].append(r)
    entries, decisions = [], []
    for n, flag in enumerate(flags, 1):
        kept = by_key[(flag["source"], flag["file"])]
        all_copies = copies[(flag["source"], flag["file"].split("/")[-1])]
        differ = [c for c in all_copies if classes(c) != classes(kept)]
        total = len(all_copies) + 1
        root = ROOTS[flag["source"]]
        priority = len(differ) * 2 > total
        title = (f"#{n} [{flag['split']}] {flag['file'].split('/')[-1]}: {len(differ)} of {total} copies "
                 f"disagree with the kept label" + (" (CHECK FIRST)" if priority else ""))
        entries.append((not priority, n, title, [tile(root / flag["file"], "KEPT in v2")] +
                        [tile(root / c["file"], "removed copy") for c in differ[:MAX_COPIES]]))
        decisions.append([n, flag["split"], flag["file"], "yes" if priority else "no"])
    for source, stem, title in EXTRA:
        found = sorted(ROOTS[source].rglob(stem + ".jpg"))
        if found:
            entries.append((False, 0, f"#T11 [test] {title} (CHECK FIRST)", [tile(found[0], "KEPT in v2")]))
            decisions.append(["T11", "test", found[0].relative_to(ROOTS[source]).as_posix(), "yes"])
    OUT.mkdir(parents=True, exist_ok=True)
    body = "".join(f"<section><h2>{html.escape(t)}</h2><div>{''.join(tiles)}</div></section>"
                   for _, _, t, tiles in sorted(entries, key=lambda e: e[:2]))
    (OUT / "index.html").write_text(
        "<!doctype html><meta charset=utf-8><title>NIRAI label review</title><style>body{font-family:sans-serif}"
        "div{display:flex;flex-wrap:wrap;gap:8px}figure{margin:0;font-size:12px}h2{font-size:15px}</style>"
        "<h1>Label review: green = crop, red = weed</h1><p>Nothing here changes a label. Write your decision in "
        "decisions.csv: keep, change to crop, change to weed, exclude, or unsure.</p>" + body, encoding="utf-8")
    sheet = OUT / "decisions.csv"
    if not sheet.exists():
        with open(sheet, "w", newline="", encoding="utf-8") as f:
            w = csv.writer(f, lineterminator="\n")
            w.writerow(["number", "split", "file", "check_first", "decision", "notes"])
            w.writerows(d + ["", ""] for d in decisions)
    print(f"{len(entries)} entries, {sum(not e[0] for e in entries)} to check first -> {OUT / 'index.html'}")


if __name__ == "__main__":
    main()
