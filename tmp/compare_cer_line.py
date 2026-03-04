"""
tmp/compare_cer_line.py - Line-CER(A방법: bbox 행 그루핑) vs 기존 CER 실제 데이터 비교
td0100-A 검증용 | 2026-02-26
"""
import json
import sys
from pathlib import Path

ROOT = Path(__file__).parent.parent
sys.path.insert(0, str(ROOT / "src"))

from td3006_accuracy_evaluator import calc_cer, calc_cer_line_aligned, group_ocr_to_lines

GT_DIR   = ROOT / "data/output/selected_pages"
OCR_DIR  = ROOT / "data/output/ocr_results"
LIBS     = ["easy", "paddle", "tesseract", "doctr"]
VERSION  = "v1_normal"

def load_gt(page_stem: str) -> str:
    path = GT_DIR / f"{page_stem}.txt"
    return path.read_text(encoding="utf-8").strip() if path.exists() else ""

def load_ocr_items(json_path: Path) -> list:
    with open(json_path, encoding="utf-8") as f:
        return json.load(f)

def page_stem_from_json(json_path: Path) -> str:
    # population_2025_2045_p017_normal.json → population_2025_2045_p017
    name = json_path.stem  # e.g. population_2025_2045_p017_normal
    return "_".join(name.split("_")[:-1])  # remove last part (_normal)

# -----------------------------------------------------------------------
rows = []

for lib in LIBS:
    lib_dir = OCR_DIR / lib / VERSION
    if not lib_dir.exists():
        continue
    for json_path in sorted(lib_dir.glob("*.json")):
        page_stem = page_stem_from_json(json_path)
        gt = load_gt(page_stem)
        if not gt:
            continue
        items = load_ocr_items(json_path)
        # 기존: y정렬 후 단순 연결
        pred_raw  = "\n".join(it["text"] for it in sorted(items, key=lambda x: min(p[1] for p in x["bbox"])) if it.get("text","").strip())
        # A방법: bbox 행 그루핑
        pred_grouped = group_ocr_to_lines(items)

        cer_doc      = calc_cer(gt, pred_raw)
        cer_line_raw = calc_cer_line_aligned(gt, pred_raw)       # 이전 방식
        cer_line_grp = calc_cer_line_aligned(gt, pred_grouped)   # A방법

        rows.append({
            "lib": lib,
            "page": page_stem,
            "doc_cer":      cer_doc,
            "line_raw_cer": cer_line_raw,
            "line_grp_cer": cer_line_grp,
            "diff_raw": cer_doc - cer_line_raw,
            "diff_grp": cer_doc - cer_line_grp,
            "improve_pct": (cer_doc - cer_line_grp) / cer_doc * 100 if cer_doc > 0 else 0,
        })

# -----------------------------------------------------------------------
# 출력
W = 105
print(f"\n{'='*W}")
print(f"{'라이브러리':<10} {'페이지':<33} {'Doc-CER':>8} {'Line(이전)':>10} {'Line(A방법)':>11} {'A개선율':>8}")
print(f"{'-'*W}")

prev_lib = None
lib_doc = lib_raw = lib_grp = lib_cnt = 0
lib_totals = {}

for r in rows:
    if r["lib"] != prev_lib:
        if prev_lib is not None:
            ad = lib_doc/lib_cnt; ar = lib_raw/lib_cnt; ag = lib_grp/lib_cnt
            print(f"{'-'*W}")
            print(f"{'  평균':<10} {'':<33} {ad:>8.4f} {ar:>10.4f} {ag:>11.4f} {(ad-ag)/ad*100:>7.1f}%")
            print()
            lib_totals[prev_lib] = (ad, ar, ag)
        lib_doc = lib_raw = lib_grp = lib_cnt = 0
        prev_lib = r["lib"]
        print(f"  [{r['lib'].upper()}]")

    flag = "+" if r["improve_pct"] > 1 else ("-" if r["improve_pct"] < -1 else " ")
    print(f"{'':10} {r['page']:<33} {r['doc_cer']:>8.4f} {r['line_raw_cer']:>10.4f} {r['line_grp_cer']:>11.4f} {flag}{abs(r['improve_pct']):>6.1f}%")
    lib_doc += r["doc_cer"]; lib_raw += r["line_raw_cer"]; lib_grp += r["line_grp_cer"]; lib_cnt += 1

if lib_cnt > 0:
    ad = lib_doc/lib_cnt; ar = lib_raw/lib_cnt; ag = lib_grp/lib_cnt
    print(f"{'-'*W}")
    print(f"{'  평균':<10} {'':<33} {ad:>8.4f} {ar:>10.4f} {ag:>11.4f} {(ad-ag)/ad*100:>7.1f}%")
    lib_totals[prev_lib] = (ad, ar, ag)

# -----------------------------------------------------------------------
# 종합 요약
print(f"\n{'='*W}")
print("종합 요약 (v1_normal, 16페이지 | + 개선, - 악화)")
print(f"{'라이브러리':<12} {'Doc-CER':>9} {'Line이전':>9} {'Line-A방법':>11} {'이전대비':>9} {'A방법개선율':>11}")
print(f"{'-'*65}")
for lib, (d, r, g) in lib_totals.items():
    old_chg = (d-r)/d*100; new_chg = (d-g)/d*100
    print(f"{lib:<12} {d:>9.4f} {r:>9.4f} {g:>11.4f} {old_chg:>+8.1f}% {new_chg:>+10.1f}%")
print(f"{'='*W}\n")
