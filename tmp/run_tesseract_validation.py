"""
tmp/run_tesseract_validation.py - Tesseract 검증+리포트 통합
- result_validation_tesseract.json 생성
- comparative_validation.json 3종 라이브러리로 업데이트
- comparison_report CSV/JSON 3종 라이브러리로 재생성
- 버전별 CSV 3종 라이브러리로 재생성
- 차트 2종 3종 라이브러리로 재생성
"""
import sys
import json
from pathlib import Path

PROJECT_ROOT = Path(__file__).parent.parent
sys.path.insert(0, str(PROJECT_ROOT / "src"))

OCR_DIR  = PROJECT_ROOT / "data/output/ocr_results"
GT_DIR   = PROJECT_ROOT / "data/output/selected_pages"
REPORTS  = PROJECT_ROOT / "data/output/reports"

from td3006_accuracy_evaluator import (
    calc_cer, calc_wer, detect_anomaly,
    monotonicity_check, ttest_libs, detect_threshold_stage
)
from td3007_report_generator import (
    generate_comparison_report, generate_version_reports,
    plot_cer_comparison, plot_degradation_curve
)


def load_ocr_text(json_path: Path) -> str:
    data = json.loads(json_path.read_text(encoding="utf-8"))
    return " ".join(item["text"] for item in data if item.get("text", "").strip())


def load_gt_text(stem_base: str) -> str:
    for suffix in ["_normal", "_noise10", "_noise30", "_noise50", "_noise70", "_noise90",
                   "_distort10", "_distort30", "_distort50", "_distort70", "_distort90"]:
        if stem_base.endswith(suffix):
            stem_base = stem_base[: -len(suffix)]
            break
    gt_path = GT_DIR / f"{stem_base}.txt"
    if not gt_path.exists():
        return ""
    return gt_path.read_text(encoding="utf-8").strip()


def avg(lst): return sum(lst) / len(lst) if lst else 1.0


LIBS = ["easy", "doctr", "tesseract"]
VERSIONS = {
    "v1": ["v1_normal"],
    "v2": ["v2_noise30", "v2_noise50", "v2_distort30", "v2_distort50"],
    "v3": ["v3_noise70", "v3_noise90", "v3_distort70", "v3_distort90"],
}

# lib별, version별 CER 집계
lib_version_cer: dict[str, dict[str, list[float]]] = {lib: {} for lib in LIBS}

# ─────────────────────────────────────────
# T26: result_validation_{lib}.json (tesseract 신규 + easy/doctr 재생성)
# ─────────────────────────────────────────
print("=" * 55)
print("T26: result_validation_{lib}.json 생성")
print("=" * 55)

for lib in LIBS:
    lib_dir = OCR_DIR / lib
    page_results = []
    cer_list: list[float] = []

    for ver_key, subdirs in VERSIONS.items():
        for subdir in subdirs:
            sub_dir = lib_dir / subdir
            if not sub_dir.exists():
                continue
            for json_file in sorted(sub_dir.glob("*.json")):
                ocr_text  = load_ocr_text(json_file)
                gt_text   = load_gt_text(json_file.stem)
                cer_val   = calc_cer(gt_text, ocr_text) if gt_text else 1.0
                wer_val   = calc_wer(gt_text, ocr_text) if gt_text else 1.0
                data_raw  = json.loads(json_file.read_text(encoding="utf-8"))
                anomaly   = detect_anomaly(data_raw)
                page_results.append({
                    "file": json_file.name,
                    "version": ver_key,
                    "subdir": subdir,
                    "cer": round(cer_val, 4),
                    "wer": round(wer_val, 4),
                    "anomaly": anomaly,
                })
                cer_list.append(cer_val)
                lib_version_cer[lib].setdefault(ver_key, []).append(cer_val)

    avg_cer = avg(cer_list)
    report = {
        "library": lib,
        "total_files": len(page_results),
        "avg_cer": round(avg_cer, 4),
        "page_results": page_results,
    }
    out = REPORTS / f"result_validation_{lib}.json"
    REPORTS.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"[{lib}] {len(page_results)}개 파일, avg_CER={avg_cer:.4f}")


# ─────────────────────────────────────────
# T30: comparative_validation.json (3종)
# ─────────────────────────────────────────
print("\n" + "=" * 55)
print("T30: comparative_validation.json 생성 (3종)")
print("=" * 55)

comparative = {}

# 단조성 확인
mono = {}
for lib in LIBS:
    v1_list = lib_version_cer[lib].get("v1", [1.0])
    v2_list = lib_version_cer[lib].get("v2", [1.0])
    v3_list = lib_version_cer[lib].get("v3", [1.0])
    mono[lib] = monotonicity_check(v1_list, v2_list, v3_list)
    print(f"  [{lib}] v1={avg(v1_list):.4f} v2={avg(v2_list):.4f} v3={avg(v3_list):.4f} → {mono[lib]}")
comparative["monotonicity"] = mono

# 유의미성: easy vs doctr, easy vs tesseract
sig = {}
if "v1" in lib_version_cer["easy"] and "v1" in lib_version_cer["doctr"]:
    sig["easy_vs_doctr_v1"] = ttest_libs(lib_version_cer["easy"]["v1"], lib_version_cer["doctr"]["v1"])
if "v1" in lib_version_cer["easy"] and "v1" in lib_version_cer["tesseract"]:
    sig["easy_vs_tesseract_v1"] = ttest_libs(lib_version_cer["easy"]["v1"], lib_version_cer["tesseract"]["v1"])
if "v1" in lib_version_cer["doctr"] and "v1" in lib_version_cer["tesseract"]:
    sig["doctr_vs_tesseract_v1"] = ttest_libs(lib_version_cer["doctr"]["v1"], lib_version_cer["tesseract"]["v1"])
comparative["significance"] = sig
for pair, s in sig.items():
    print(f"  [t-test] {pair}: p={s['p_value']:.4f}, sig={s['significant']}, d={s['cohens_d']:.4f}")

# 임계 단계 탐지
threshold = {}
for lib in LIBS:
    stage_cer_list = [
        avg(lib_version_cer[lib].get("v1", [1.0])),
        avg(lib_version_cer[lib].get("v2", [1.0])),
        avg(lib_version_cer[lib].get("v3", [1.0])),
    ]
    thr = detect_threshold_stage(stage_cer_list)
    threshold[lib] = thr
    print(f"  [{lib}] 임계 탐지: {thr}")
comparative["threshold_detection"] = threshold

out_comp = REPORTS / "comparative_validation.json"
out_comp.write_text(json.dumps(comparative, ensure_ascii=False, indent=2), encoding="utf-8")
print(f"\n저장: {out_comp.name}")


# ─────────────────────────────────────────
# T32~T35: 비교 리포트 + 시각화 (3종)
# ─────────────────────────────────────────
print("\n" + "=" * 55)
print("T32~T35: 리포트 + 시각화 생성 (3종)")
print("=" * 55)

# CER 데이터: {lib: {condition: avg_cer}}
cer_data = {}
for lib in LIBS:
    cer_data[lib] = {
        ver_key: round(avg(cer_list), 4)
        for ver_key, cer_list in lib_version_cer[lib].items()
    }

perf_data = {lib: {"processing_time_sec": 0.0, "peak_memory_mb": 0.0} for lib in LIBS}

# T32
csv_path, json_path = generate_comparison_report(cer_data, perf_data, REPORTS)
print(f"T32: {csv_path.name}, {json_path.name}")

# T33: 버전별 CSV
def ver_subdir_cer(ver_key):
    result = {}
    for lib in LIBS:
        result[lib] = {}
        for subdir in VERSIONS[ver_key]:
            sub_dir = OCR_DIR / lib / subdir
            if not sub_dir.exists():
                continue
            cers_sub = []
            for jf in sorted(sub_dir.glob("*.json")):
                ocr_text = load_ocr_text(jf)
                gt_text  = load_gt_text(jf.stem)
                cers_sub.append(calc_cer(gt_text, ocr_text) if gt_text else 1.0)
            if cers_sub:
                result[lib][subdir] = round(avg(cers_sub), 4)
    return result

v1_cer = ver_subdir_cer("v1")
v2_cer = ver_subdir_cer("v2")
v3_cer = ver_subdir_cer("v3")
version_paths = generate_version_reports(v1_cer, v2_cer, v3_cer, REPORTS)
print(f"T33: {[p.name for p in version_paths]}")

# T34
chart1 = plot_cer_comparison(cer_data, REPORTS / "chart_cer_comparison.png")
print(f"T34: {chart1.name}")

# T35
cer_by_stage = {
    lib: [
        avg(lib_version_cer[lib].get("v1", [1.0])),
        avg(lib_version_cer[lib].get("v2", [1.0])),
        avg(lib_version_cer[lib].get("v3", [1.0])),
    ]
    for lib in LIBS
}
chart2 = plot_degradation_curve(cer_by_stage, REPORTS / "chart_degradation_curve.png")
print(f"T35: {chart2.name}")

print("\n모든 리포트 생성 완료 (3종 라이브러리)")
print(f"결과 위치: {REPORTS}")

# 최종 통계 출력
print("\n=== 최종 통계 ===")
for lib in LIBS:
    v1 = avg(lib_version_cer[lib].get("v1", []))
    v2 = avg(lib_version_cer[lib].get("v2", []))
    v3 = avg(lib_version_cer[lib].get("v3", []))
    print(f"[{lib:10s}] v1={v1:.4f}  v2={v2:.4f}  v3={v3:.4f}")
