"""
tmp/run_per_pdf_stats.py - PDF별 통계 계산
population_2025_2045 vs tax_policy_2025 분리 통계
"""
import sys
import json
from pathlib import Path

PROJECT_ROOT = Path(__file__).parent.parent
sys.path.insert(0, str(PROJECT_ROOT / "src"))

OCR_DIR = PROJECT_ROOT / "data/output/ocr_results"
GT_DIR  = PROJECT_ROOT / "data/output/selected_pages"

from td3006_accuracy_evaluator import calc_cer, calc_wer

def load_ocr_text(json_path):
    data = json.loads(json_path.read_text(encoding="utf-8"))
    return " ".join(item["text"] for item in data if item.get("text", "").strip())

def load_gt_text(stem_base):
    for suffix in ["_normal","_noise10","_noise30","_noise50","_noise70","_noise90",
                   "_distort10","_distort30","_distort50","_distort70","_distort90"]:
        if stem_base.endswith(suffix):
            stem_base = stem_base[:-len(suffix)]
            break
    gt_path = GT_DIR / f"{stem_base}.txt"
    if not gt_path.exists():
        return ""
    return gt_path.read_text(encoding="utf-8").strip()

def avg(lst): return sum(lst) / len(lst) if lst else 1.0

LIBS = ["easy", "doctr", "tesseract"]
VERSIONS = {
    "v1": ["v1_normal"],
    "v2": ["v2_noise30","v2_noise50","v2_distort30","v2_distort50"],
    "v3": ["v3_noise70","v3_noise90","v3_distort70","v3_distort90"],
}
PDFS = ["population_2025_2045", "tax_policy_2025"]

# per-PDF, per-lib, per-version CER
stats = {pdf: {lib: {"v1":[],"v2":[],"v3":[]} for lib in LIBS} for pdf in PDFS}

for lib in LIBS:
    for ver_key, subdirs in VERSIONS.items():
        for subdir in subdirs:
            sub_dir = OCR_DIR / lib / subdir
            if not sub_dir.exists():
                continue
            for jf in sorted(sub_dir.glob("*.json")):
                ocr_text = load_ocr_text(jf)
                gt_text  = load_gt_text(jf.stem)
                cer_val  = calc_cer(gt_text, ocr_text) if gt_text else 1.0
                # PDF 판별
                for pdf in PDFS:
                    if jf.name.startswith(pdf):
                        stats[pdf][lib][ver_key].append(cer_val)

# 출력
print("=" * 60)
print("PDF별 라이브러리별 CER 통계")
print("=" * 60)
for pdf in PDFS:
    print(f"\n[{pdf}]")
    print(f"{'라이브러리':<12} {'v1':>8} {'v2':>8} {'v3':>8} {'전체':>8}")
    print("-" * 48)
    for lib in LIBS:
        v1 = avg(stats[pdf][lib]["v1"])
        v2 = avg(stats[pdf][lib]["v2"])
        v3 = avg(stats[pdf][lib]["v3"])
        all_cer = stats[pdf][lib]["v1"] + stats[pdf][lib]["v2"] + stats[pdf][lib]["v3"]
        total = avg(all_cer)
        print(f"{lib:<12} {v1:>8.4f} {v2:>8.4f} {v3:>8.4f} {total:>8.4f}")

print("\n" + "=" * 60)
print("전체 (2 PDF 합산)")
print("=" * 60)
print(f"{'라이브러리':<12} {'v1':>8} {'v2':>8} {'v3':>8} {'전체':>8}")
print("-" * 48)
for lib in LIBS:
    all_v1 = [c for pdf in PDFS for c in stats[pdf][lib]["v1"]]
    all_v2 = [c for pdf in PDFS for c in stats[pdf][lib]["v2"]]
    all_v3 = [c for pdf in PDFS for c in stats[pdf][lib]["v3"]]
    all_all = all_v1 + all_v2 + all_v3
    print(f"{lib:<12} {avg(all_v1):>8.4f} {avg(all_v2):>8.4f} {avg(all_v3):>8.4f} {avg(all_all):>8.4f}")
