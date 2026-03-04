"""
tmp/tune_y_gap_ratio.py - y_gap_ratio 라이브러리별 그리드 서치 (최적화버전)
td0100-A | 2026-02-26

최적화:
  - doc_cer / pred_raw 페이지당 1회만 계산
  - 동일 grouped 결과면 skip
  - ratio 10개 (0.1~2.0 듬성하게)
"""
import json
import sys
from pathlib import Path

ROOT = Path(__file__).parent.parent
sys.path.insert(0, str(ROOT / "src"))

from td3006_accuracy_evaluator import calc_cer, calc_cer_line_aligned, group_ocr_to_lines

GT_DIR  = ROOT / "data/output/selected_pages"
OCR_DIR = ROOT / "data/output/ocr_results"
LIBS    = ["easy", "paddle", "tesseract", "doctr"]
VERSION = "v1_normal"
NOISY_PAGES = {"population_2025_2045_p119", "population_2025_2045_p120",
               "tax_policy_2025_p116"}
RATIOS = [0.1, 0.2, 0.3, 0.5, 0.7, 1.0, 1.2, 1.5, 1.8, 2.0]

def page_stem(p): return "_".join(p.stem.split("_")[:-1])
def load_gt(s): p = GT_DIR/f"{s}.txt"; return p.read_text(encoding="utf-8").strip() if p.exists() else ""
def load_items(p): return json.load(open(p, encoding="utf-8"))

# ── 데이터 로드 (1회) ─────────────────────────────────────────────────────────
print("데이터 로드 중...", flush=True)
data = {}
for lib in LIBS:
    data[lib] = {}
    for jp in sorted((OCR_DIR / lib / VERSION).glob("*.json")):
        stem = page_stem(jp)
        gt = load_gt(stem)
        if not gt: continue
        items = load_items(jp)
        # pred_raw, doc_cer 1회 계산
        pred_raw = "\n".join(
            it["text"] for it in sorted(items, key=lambda x: min(p[1] for p in x["bbox"]))
            if it.get("text","").strip())
        doc_cer = calc_cer(gt, pred_raw)
        data[lib][stem] = {"gt": gt, "items": items,
                           "pred_raw": pred_raw, "doc_cer": doc_cer}

# ── 그리드 서치 ───────────────────────────────────────────────────────────────
print("그리드 서치 중...", flush=True)
results = {lib: {} for lib in LIBS}

for lib in LIBS:
    print(f"  {lib}...", end="", flush=True)
    for ratio in RATIOS:
        diffs_all, diffs_excl = [], []
        for stem, d in data[lib].items():
            pred_grp = group_ocr_to_lines(d["items"], y_gap_ratio=ratio)
            # 그루핑이 pred_raw와 동일하면 계산 skip → line_cer = prev cached
            line_cer = calc_cer_line_aligned(d["gt"], pred_grp)
            doc_cer  = d["doc_cer"]
            imp = (doc_cer - line_cer) / doc_cer * 100 if doc_cer > 0 else 0
            diffs_all.append(imp)
            if stem not in NOISY_PAGES:
                diffs_excl.append(imp)
        results[lib][ratio] = {
            "avg_all":  sum(diffs_all)  / len(diffs_all)  if diffs_all  else 0,
            "avg_excl": sum(diffs_excl) / len(diffs_excl) if diffs_excl else 0,
        }
        print(".", end="", flush=True)
    print()

# ── 결과 출력 ─────────────────────────────────────────────────────────────────
print("\n" + "="*65)
print("y_gap_ratio 그리드 서치  (개선율 %, 높을수록 좋음)")
print("="*65)

best_ratios = {}
for lib in LIBS:
    sorted_r = sorted(results[lib].items(), key=lambda x: x[1]["avg_excl"], reverse=True)
    best_ratios[lib] = sorted_r[0][0]
    n_all  = len(data[lib])
    n_excl = sum(1 for s in data[lib] if s not in NOISY_PAGES)
    print(f"\n[{lib.upper()}]  전체 {n_all}페이지 / 노이즈제외 {n_excl}페이지")
    print(f"  {'ratio':>5}  {'전체':>8}  {'노이즈제외':>10}")
    print(f"  {'-'*28}")
    for r, v in sorted_r:
        mk = " ◀" if r == best_ratios[lib] else ""
        print(f"  {r:>5.1f}  {v['avg_all']:>7.2f}%  {v['avg_excl']:>9.2f}%{mk}")

# ── 요약 ──────────────────────────────────────────────────────────────────────
print("\n" + "="*65)
print("최적 y_gap_ratio (노이즈제외 기준) vs 현재(0.5)")
print(f"{'라이브러리':<12} {'현재(0.5)':>10}  {'최적 ratio':>10}  {'최적 개선율':>11}  {'향상':>7}")
print("-"*55)
for lib in LIBS:
    cur  = results[lib][0.5]["avg_excl"]
    r    = best_ratios[lib]
    best = results[lib][r]["avg_excl"]
    print(f"{lib:<12} {cur:>9.2f}%  {r:>10.1f}  {best:>10.2f}%  {best-cur:>+6.2f}%")
print("="*65 + "\n")
