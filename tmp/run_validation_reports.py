"""
tmp/run_validation_reports.py - 검증 + 리포트 생성 파이프라인
T26: result_validation_{lib}.json
T30: comparative_validation.json
T32~T35: 비교 리포트 + 시각화 차트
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
    calc_cer_line_aligned, calc_wer, detect_anomaly,
    monotonicity_check, ttest_libs, detect_threshold_stage
)
from td3007_report_generator import (
    generate_comparison_report, generate_version_reports,
    plot_cer_comparison, plot_degradation_curve
)


# ─────────────────────────────────────────
# 헬퍼: OCR JSON → 전체 텍스트 합치기
# ─────────────────────────────────────────
def load_ocr_text(json_path: Path) -> str:
    """OCR JSON → y좌표 정렬 후 개행 연결 (T39: calc_cer_line_aligned 대응)"""
    data = json.loads(json_path.read_text(encoding="utf-8"))
    items = [item for item in data if item.get("text", "").strip()]
    sorted_items = sorted(items, key=lambda x: min(p[1] for p in x["bbox"]) if x.get("bbox") else 0)
    return "\n".join(item["text"] for item in sorted_items)


def load_gt_text(stem_base: str) -> str:
    """stem_base: 예) population_2025_2045_p017"""
    # normal/noise/distort stem → 원본 stem 추출
    # population_2025_2045_p017_normal → population_2025_2045_p017
    for suffix in ["_normal", "_noise10", "_noise30", "_noise50", "_noise70", "_noise90",
                   "_distort10", "_distort30", "_distort50", "_distort70", "_distort90"]:
        if stem_base.endswith(suffix):
            stem_base = stem_base[: -len(suffix)]
            break
    gt_path = GT_DIR / f"{stem_base}.txt"
    if not gt_path.exists():
        return ""
    return gt_path.read_text(encoding="utf-8").strip()


# ─────────────────────────────────────────
# T26: result_validation_{lib}.json
# ─────────────────────────────────────────
print("=" * 55)
print("T26: result_validation_{lib}.json 생성")
print("=" * 55)

LIBS = ["easy", "doctr", "tesseract", "paddle"]
VERSIONS = {
    "v1": ["v1_normal"],
    "v2": ["v2_noise30", "v2_noise50", "v2_distort30", "v2_distort50"],
    "v3": ["v3_noise70", "v3_noise90", "v3_distort70", "v3_distort90"],
}

# lib별, version별 CER 집계 (비교 검증에 사용)
# lib_version_cer[lib][ver] = [cer1, cer2, ...]
lib_version_cer: dict[str, dict[str, list[float]]] = {lib: {} for lib in LIBS}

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
                cer_val   = calc_cer_line_aligned(gt_text, ocr_text) if gt_text else 1.0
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

    avg_cer = sum(cer_list) / len(cer_list) if cer_list else 0
    report = {
        "library": lib,
        "total_files": len(page_results),
        "avg_cer": round(avg_cer, 4),
        "page_results": page_results,
    }
    out = REPORTS / f"result_validation_{lib}.json"
    REPORTS.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"[{lib}] {len(page_results)}개 파일, avg_CER={avg_cer:.4f} → {out.name}")


# ─────────────────────────────────────────
# T30: comparative_validation.json
# ─────────────────────────────────────────
print("\n" + "=" * 55)
print("T30: comparative_validation.json 생성")
print("=" * 55)

def avg(lst): return sum(lst) / len(lst) if lst else 1.0

comparative = {}

# 단조성 확인: v1 < v2 < v3 (리스트 전달)
mono = {}
for lib in LIBS:
    v1_list = lib_version_cer[lib].get("v1", [1.0])
    v2_list = lib_version_cer[lib].get("v2", [1.0])
    v3_list = lib_version_cer[lib].get("v3", [1.0])
    mono[lib] = monotonicity_check(v1_list, v2_list, v3_list)
    v1_avg = avg(v1_list); v2_avg = avg(v2_list); v3_avg = avg(v3_list)
    print(f"  [{lib}] 단조성: v1={v1_avg:.4f} → v2={v2_avg:.4f} → v3={v3_avg:.4f} → {mono[lib]}")

comparative["monotonicity"] = mono

# 유의미성 검증: easy vs doctr (v1)
if all("v1" in lib_version_cer[lib] for lib in LIBS):
    cer_easy_v1  = lib_version_cer["easy"]["v1"]
    cer_doctr_v1 = lib_version_cer["doctr"]["v1"]
    sig = ttest_libs(cer_easy_v1, cer_doctr_v1)
    comparative["significance"] = {"easy_vs_doctr_v1": sig}
    print(f"  [t-test] easy vs doctr v1: p={sig['p_value']:.4f}, significant={sig['significant']}, d={sig['cohens_d']:.4f}")

# 임계 단계 탐지 (노이즈 단계별 - list[float] 형식)
threshold = {}
for lib in LIBS:
    # [stage1_avg_cer, stage2_avg_cer, stage3_avg_cer]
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
# T32~T35: 비교 리포트 + 시각화
# ─────────────────────────────────────────
print("\n" + "=" * 55)
print("T32~T35: 리포트 + 시각화 생성")
print("=" * 55)

# CER 데이터: {lib: {condition: avg_cer}}
cer_data = {}
for lib in LIBS:
    cer_data[lib] = {}
    for ver_key, subdirs in VERSIONS.items():
        for subdir in subdirs:
            cers = [r["cer"] for r in [] ]  # 빌드용 placeholder
    # lib_version_cer로 구성
    for ver_key, cer_list in lib_version_cer[lib].items():
        cer_data[lib][ver_key] = round(avg(cer_list), 4)

# 성능 데이터
perf_data = {lib: {"processing_time_sec": 0.0, "peak_memory_mb": 0.0} for lib in LIBS}

# T32: 비교 리포트 CSV+JSON
csv_path, json_path = generate_comparison_report(cer_data, perf_data, REPORTS)
print(f"T32: {csv_path.name}, {json_path.name}")

# T33: 버전별 CSV {lib: {subdir: avg_cer}}
def ver_subdir_cer(ver_key):
    result = {}
    for lib in LIBS:
        result[lib] = {}
        for ver_key2, subdirs in VERSIONS.items():
            if ver_key2 == ver_key:
                for subdir in subdirs:
                    sub_dir = OCR_DIR / lib / subdir
                    if not sub_dir.exists():
                        continue
                    cers_sub = []
                    for jf in sorted(sub_dir.glob("*.json")):
                        ocr_text = load_ocr_text(jf)
                        gt_text  = load_gt_text(jf.stem)
                        cers_sub.append(calc_cer_line_aligned(gt_text, ocr_text) if gt_text else 1.0)
                    if cers_sub:
                        result[lib][subdir] = round(avg(cers_sub), 4)
    return result

v1_cer = ver_subdir_cer("v1")
v2_cer = ver_subdir_cer("v2")
v3_cer = ver_subdir_cer("v3")
version_paths = generate_version_reports(v1_cer, v2_cer, v3_cer, REPORTS)
print(f"T33: {[p.name for p in version_paths]}")

# T34: CER 비교 차트 {lib: {condition: cer}} 형식
chart1 = plot_cer_comparison(cer_data, REPORTS / "chart_cer_comparison.png")
print(f"T34: {chart1.name}")

# T35: 성능 저하 곡선 {lib: [stage1, stage2, stage3]}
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

print("\n모든 리포트 생성 완료")
print(f"결과 위치: {REPORTS}")
