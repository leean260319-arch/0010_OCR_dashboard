"""
src/report_generator.py - OCR 성능 비교 리포트 및 시각화 모듈
버전: v1.0 | 작성일: 2026-02-23

기능:
  - 라이브러리 x 조건 x 단계 비교 CSV/JSON 리포트
  - 버전별(v1.0/v2.0/v3.0) 리포트
  - CER 비교 막대 차트
  - 단계별 성능 저하 곡선 차트
"""
import json
import csv
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt


# ---------------------------------------------------------------------------
# 비교 리포트
# ---------------------------------------------------------------------------

def generate_comparison_report(
    cer_data: dict[str, dict[str, float]],
    perf_data: dict[str, dict[str, float]],
    output_dir: Path | str,
) -> tuple[Path, Path]:
    """라이브러리별 CER 및 성능 지표 비교 리포트 생성.

    Args:
        cer_data: {lib_name: {condition: cer_value}}
        perf_data: {lib_name: {processing_time_sec, peak_memory_mb}}
        output_dir: 출력 디렉토리

    Returns:
        (csv_path, json_path)
    """
    output_dir = Path(output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)

    # JSON 생성
    report = {}
    for lib, cer_by_cond in cer_data.items():
        report[lib] = {
            "cer": cer_by_cond,
            "performance": perf_data.get(lib, {}),
        }
    json_path = output_dir / "comparison_report.json"
    json_path.write_text(
        json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8"
    )

    # CSV 생성
    csv_path = output_dir / "comparison_report.csv"
    libs = list(cer_data.keys())
    conditions = list(next(iter(cer_data.values())).keys())

    with csv_path.open("w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerow(["library", "condition", "cer",
                         "processing_time_sec", "peak_memory_mb"])
        for lib in libs:
            perf = perf_data.get(lib, {})
            for cond, cer in cer_data[lib].items():
                writer.writerow([
                    lib, cond, cer,
                    perf.get("processing_time_sec", ""),
                    perf.get("peak_memory_mb", ""),
                ])

    return csv_path, json_path


# ---------------------------------------------------------------------------
# 버전별 리포트
# ---------------------------------------------------------------------------

def generate_version_reports(
    v1_cer: dict[str, dict[str, float]],
    v2_cer: dict[str, dict[str, float]],
    v3_cer: dict[str, dict[str, float]],
    output_dir: Path | str,
) -> list[Path]:
    """v1.0 / v2.0 / v3.0 버전별 CER 리포트 CSV 생성.

    Args:
        v1_cer: {lib: {condition: cer}} 정상 이미지 기준
        v2_cer: {lib: {condition: cer}} 중간 오염 기준
        v3_cer: {lib: {condition: cer}} 극단 오염 기준
        output_dir: 출력 디렉토리

    Returns:
        [v1_path, v2_path, v3_path]
    """
    output_dir = Path(output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)
    paths = []

    for version, cer_data in [
        ("v1.0_baseline", v1_cer),
        ("v2.0_medium", v2_cer),
        ("v3.0_extreme", v3_cer),
    ]:
        csv_path = output_dir / f"{version}.csv"
        with csv_path.open("w", newline="", encoding="utf-8") as f:
            writer = csv.writer(f)
            writer.writerow(["library", "condition", "cer"])
            for lib, by_cond in cer_data.items():
                for cond, cer in by_cond.items():
                    writer.writerow([lib, cond, cer])
        paths.append(csv_path)

    return paths


# ---------------------------------------------------------------------------
# 시각화
# ---------------------------------------------------------------------------

def plot_cer_comparison(
    cer_data: dict[str, dict[str, float]],
    output_path: Path | str,
) -> Path:
    """라이브러리별 CER 비교 막대 차트 생성.

    Args:
        cer_data: {lib_name: {condition: cer_value}}
        output_path: 저장 경로 (.png)

    Returns:
        저장된 파일 Path
    """
    output_path = Path(output_path)
    output_path.parent.mkdir(parents=True, exist_ok=True)

    libs = list(cer_data.keys())
    # 조건별 평균 CER
    avg_cer = [sum(v.values()) / len(v) for v in cer_data.values()]

    fig, ax = plt.subplots(figsize=(8, 5))
    ax.bar(libs, avg_cer, color=["#4C72B0", "#DD8452", "#55A868", "#C44E52"])
    ax.set_xlabel("OCR Library")
    ax.set_ylabel("Average CER")
    ax.set_title("OCR Library CER Comparison")
    ax.set_ylim(0, 1.0)
    plt.tight_layout()
    fig.savefig(str(output_path), dpi=150)
    plt.close(fig)

    return output_path


def plot_degradation_curve(
    cer_by_stage: dict[str, list[float]],
    output_path: Path | str,
) -> Path:
    """노이즈 단계별 CER 성능 저하 곡선 차트 생성.

    Args:
        cer_by_stage: {lib_name: [cer_stage1, cer_stage2, ...]}
        output_path: 저장 경로 (.png)

    Returns:
        저장된 파일 Path
    """
    output_path = Path(output_path)
    output_path.parent.mkdir(parents=True, exist_ok=True)

    fig, ax = plt.subplots(figsize=(9, 5))
    colors = ["#4C72B0", "#DD8452", "#55A868", "#C44E52"]
    markers = ["o", "s", "^", "D"]

    for i, (lib, cer_list) in enumerate(cer_by_stage.items()):
        stages = list(range(1, len(cer_list) + 1))
        ax.plot(stages, cer_list,
                label=lib,
                color=colors[i % len(colors)],
                marker=markers[i % len(markers)],
                linewidth=2)

    ax.axhline(y=0.5, color="red", linestyle="--", alpha=0.7, label="CER 50% threshold")
    ax.set_xlabel("Noise Stage")
    ax.set_ylabel("CER")
    ax.set_title("Performance Degradation by Noise Stage")
    ax.legend()
    ax.set_ylim(0, 1.0)
    plt.tight_layout()
    fig.savefig(str(output_path), dpi=150)
    plt.close(fig)

    return output_path
