"""
tmp/tune_easyocr_lang.py - EasyOCR 언어 설정 비교
['ko', 'en'] vs ['ko'] 단독
측정: calc_cer_line_aligned (y정렬)
"""
import sys
import time
from pathlib import Path

ROOT = Path(__file__).parent.parent
sys.path.insert(0, str(ROOT / "src"))

from td3006_accuracy_evaluator import calc_cer_line_aligned

IMG_DIR = ROOT / "data/04_normal"
GT_DIR  = ROOT / "data/output/selected_pages"

TEST_PAGES = [
    "bok_economic_outlook_2025_02_p010",
    "bok_economic_outlook_2025_02_p013",
    "bok_economic_outlook_2025_02_p058",
    "bok_economic_outlook_2025_02_p064",
    "tax_policy_2025_p008",
    "tax_policy_2025_p009",
    "tax_policy_2025_p010",
    "tax_policy_2025_p013",
]

def load_gt(stem: str) -> str:
    p = GT_DIR / f"{stem}.txt"
    return p.read_text(encoding="utf-8").strip() if p.exists() else ""

def items_to_text(raw_results) -> str:
    items = [{"text": r[1], "bbox": r[0]} for r in raw_results if r[1].strip()]
    sorted_items = sorted(items, key=lambda x: min(p[1] for p in x["bbox"]))
    return "\n".join(it["text"] for it in sorted_items)

import easyocr

CONFIGS = [
    {"label": "ko+en (현재)", "langs": ["ko", "en"]},
    {"label": "ko 단독",      "langs": ["ko"]},
]

results = {}

for cfg in CONFIGS:
    label = cfg["label"]
    print(f"\n[{label}] Reader 초기화...", flush=True)
    reader = easyocr.Reader(cfg["langs"], gpu=False, verbose=False)
    print(f"[{label}] OCR 실행 중...", flush=True)

    cers = []
    t0 = time.perf_counter()
    for stem in TEST_PAGES:
        img_path = IMG_DIR / f"{stem}_normal.png"
        gt = load_gt(stem)
        if not img_path.exists() or not gt:
            continue
        raw = reader.readtext(str(img_path))
        pred = items_to_text(raw)
        cer = calc_cer_line_aligned(gt, pred)
        cers.append((stem, cer))
        print(f"  {stem}: CER={cer:.4f}", flush=True)

    elapsed = time.perf_counter() - t0
    avg = sum(c for _, c in cers) / len(cers) if cers else 1.0
    results[label] = {"cers": cers, "avg": avg, "elapsed": elapsed}
    print(f"  -> avg_CER={avg:.4f}  ({elapsed:.1f}s)")

# ── 비교 요약 ──────────────────────────────────────────────────────
print("\n" + "=" * 55)
print(f"{'설정':<20} {'avg CER':>9} {'개선율':>10} {'시간':>8}")
print("-" * 55)

baseline_avg = results["ko+en (현재)"]["avg"]
for label, r in results.items():
    diff = (baseline_avg - r["avg"]) / baseline_avg * 100
    flag = "+" if diff > 0 else ""
    print(f"{label:<20} {r['avg']:>9.4f} {flag}{diff:>8.1f}%  {r['elapsed']:>6.1f}s")

print("=" * 55)

# ── 페이지별 상세 비교 ─────────────────────────────────────────────
print("\n[페이지별 CER 비교]")
print(f"{'페이지':<40} {'ko+en':>7} {'ko단독':>8} {'차이':>7}")
print("-" * 65)

ko_en_map = {s: c for s, c in results["ko+en (현재)"]["cers"]}
ko_map    = {s: c for s, c in results["ko 단독"]["cers"]}

for stem in TEST_PAGES:
    a = ko_en_map.get(stem, 1.0)
    b = ko_map.get(stem, 1.0)
    diff = a - b
    flag = "+" if diff > 0.005 else ("-" if diff < -0.005 else " ")
    print(f"{stem:<40} {a:>7.4f} {b:>8.4f} {flag}{abs(diff):>6.4f}")
