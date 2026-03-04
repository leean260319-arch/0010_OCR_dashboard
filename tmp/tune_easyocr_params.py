"""
tmp/tune_easyocr_params.py - EasyOCR 파라미터 튜닝 실험
mag_ratio / text_threshold / canvas_size 조합 비교
측정: calc_cer_line_aligned (y정렬 방식)
"""
import sys
import time
from pathlib import Path
import numpy as np

ROOT = Path(__file__).parent.parent
sys.path.insert(0, str(ROOT / "src"))

from td3006_accuracy_evaluator import calc_cer_line_aligned

# ── 테스트 이미지 (텍스트 위주 8페이지) ──────────────────────────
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
    """EasyOCR 결과 → y정렬 텍스트"""
    items = [{"text": r[1], "bbox": r[0]} for r in raw_results if r[1].strip()]
    sorted_items = sorted(items, key=lambda x: min(p[1] for p in x["bbox"]))
    return "\n".join(it["text"] for it in sorted_items)

# ── 실험할 파라미터 조합 ──────────────────────────────────────────
CONFIGS = [
    {"label": "baseline",              "mag_ratio": 1.0, "canvas_size": 2560, "text_threshold": 0.7},
    {"label": "mag1.5",               "mag_ratio": 1.5, "canvas_size": 2560, "text_threshold": 0.7},
    {"label": "mag2.0",               "mag_ratio": 2.0, "canvas_size": 2560, "text_threshold": 0.7},
    {"label": "mag1.5+thr0.5",        "mag_ratio": 1.5, "canvas_size": 2560, "text_threshold": 0.5},
    {"label": "mag1.5+canvas3840",    "mag_ratio": 1.5, "canvas_size": 3840, "text_threshold": 0.7},
    {"label": "mag2.0+thr0.5",        "mag_ratio": 2.0, "canvas_size": 3840, "text_threshold": 0.5},
]

# ── EasyOCR Reader 초기화 ─────────────────────────────────────────
print("EasyOCR Reader 초기화 중...")
import easyocr
reader = easyocr.Reader(["ko", "en"], gpu=False, verbose=False)
print("초기화 완료\n")

# ── 실험 실행 ─────────────────────────────────────────────────────
results = {}  # config_label -> [cer, ...]

for cfg in CONFIGS:
    label = cfg["label"]
    results[label] = []
    print(f"[{label}] 실행 중...", end=" ", flush=True)
    t0 = time.perf_counter()

    for stem in TEST_PAGES:
        img_path = IMG_DIR / f"{stem}_normal.png"
        gt = load_gt(stem)
        if not img_path.exists() or not gt:
            continue
        raw = reader.readtext(
            str(img_path),
            mag_ratio=cfg["mag_ratio"],
            canvas_size=cfg["canvas_size"],
            text_threshold=cfg["text_threshold"],
        )
        pred = items_to_text(raw)
        cer = calc_cer_line_aligned(gt, pred)
        results[label].append(cer)

    elapsed = time.perf_counter() - t0
    avg_cer = sum(results[label]) / len(results[label]) if results[label] else 1.0
    print(f"avg_CER={avg_cer:.4f}  ({elapsed:.1f}s)")

# ── 결과 출력 ─────────────────────────────────────────────────────
print("\n" + "=" * 65)
print(f"{'설정':<25} {'avg CER':>9} {'baseline대비':>12} {'페이지수':>8}")
print("-" * 65)

baseline_cer = sum(results["baseline"]) / len(results["baseline"])

for cfg in CONFIGS:
    label = cfg["label"]
    vals = results[label]
    if not vals:
        continue
    avg = sum(vals) / len(vals)
    diff_pct = (baseline_cer - avg) / baseline_cer * 100
    flag = "+" if diff_pct > 0 else ""
    print(f"{label:<25} {avg:>9.4f} {flag}{diff_pct:>10.1f}% {len(vals):>8}")

print("=" * 65)
print(f"\n[best] baseline CER: {baseline_cer:.4f}")
best_label = min(results, key=lambda k: sum(results[k])/len(results[k]) if results[k] else 1.0)
best_cer = sum(results[best_label]) / len(results[best_label])
print(f"[best] 최적 설정: {best_label}  CER={best_cer:.4f}  개선율={(baseline_cer-best_cer)/baseline_cer*100:+.1f}%")
