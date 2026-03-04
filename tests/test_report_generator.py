"""
tests/test_report_generator.py - report_generator 모듈 단위 테스트
TC-T32~T35

비교 리포트 CSV/JSON, 버전별 리포트, 시각화 차트 생성 검증.
matplotlib은 Agg 백엔드 사용 (화면 없는 환경).
"""
import json
import sys
import pytest
from pathlib import Path
import matplotlib
matplotlib.use("Agg")

PROJECT_ROOT = Path(__file__).parent.parent
sys.path.insert(0, str(PROJECT_ROOT / "src"))

# 테스트용 더미 CER 데이터
SAMPLE_CER_DATA = {
    "paddle": {"normal": 0.05, "noise10": 0.08, "noise30": 0.15,
               "noise50": 0.30, "noise70": 0.50, "noise90": 0.75},
    "easy":   {"normal": 0.07, "noise10": 0.10, "noise30": 0.20,
               "noise50": 0.40, "noise70": 0.60, "noise90": 0.85},
    "tesseract": {"normal": 0.12, "noise10": 0.18, "noise30": 0.30,
                  "noise50": 0.50, "noise70": 0.70, "noise90": 0.90},
    "doctr":  {"normal": 0.10, "noise10": 0.15, "noise30": 0.25,
               "noise50": 0.45, "noise70": 0.65, "noise90": 0.88},
}

SAMPLE_PERF_DATA = {
    "paddle":    {"processing_time_sec": 1.5, "peak_memory_mb": 300.0},
    "easy":      {"processing_time_sec": 3.2, "peak_memory_mb": 450.0},
    "tesseract": {"processing_time_sec": 0.8, "peak_memory_mb": 120.0},
    "doctr":     {"processing_time_sec": 2.1, "peak_memory_mb": 380.0},
}


class TestGenerateComparisonReport:
    """비교 리포트 생성 검증 (TC-T32)"""

    def test_creates_csv_and_json(self, tmp_path):
        """TC-T32-1: CSV와 JSON 파일 모두 생성"""
        from td3007_report_generator import generate_comparison_report
        csv_path, json_path = generate_comparison_report(
            SAMPLE_CER_DATA, SAMPLE_PERF_DATA, output_dir=tmp_path
        )
        assert csv_path.exists()
        assert json_path.exists()
        assert csv_path.suffix == ".csv"
        assert json_path.suffix == ".json"

    def test_json_contains_libs(self, tmp_path):
        """TC-T32-2: JSON에 4개 라이브러리 키 포함"""
        from td3007_report_generator import generate_comparison_report
        _, json_path = generate_comparison_report(
            SAMPLE_CER_DATA, SAMPLE_PERF_DATA, output_dir=tmp_path
        )
        data = json.loads(json_path.read_text(encoding="utf-8"))
        assert set(data.keys()) == {"paddle", "easy", "tesseract", "doctr"}

    def test_csv_has_content(self, tmp_path):
        """TC-T32-3: CSV 파일이 비어있지 않음"""
        from td3007_report_generator import generate_comparison_report
        csv_path, _ = generate_comparison_report(
            SAMPLE_CER_DATA, SAMPLE_PERF_DATA, output_dir=tmp_path
        )
        assert csv_path.stat().st_size > 0


class TestGenerateVersionReports:
    """버전별 리포트 생성 검증 (TC-T33)"""

    def test_creates_three_version_files(self, tmp_path):
        """TC-T33-1: v1.0, v2.0, v3.0 CSV 파일 3개 생성"""
        from td3007_report_generator import generate_version_reports
        v1_cer = {lib: {"normal": d["normal"]} for lib, d in SAMPLE_CER_DATA.items()}
        v2_cer = {lib: {"noise30": d["noise30"], "noise50": d["noise50"]}
                  for lib, d in SAMPLE_CER_DATA.items()}
        v3_cer = {lib: {"noise70": d["noise70"], "noise90": d["noise90"]}
                  for lib, d in SAMPLE_CER_DATA.items()}
        paths = generate_version_reports(v1_cer, v2_cer, v3_cer, output_dir=tmp_path)
        assert len(paths) == 3
        for p in paths:
            assert p.exists()
            assert p.suffix == ".csv"


class TestPlotCerComparison:
    """CER 비교 막대 차트 검증 (TC-T34)"""

    def test_creates_png_file(self, tmp_path):
        """TC-T34-1: PNG 파일 생성"""
        from td3007_report_generator import plot_cer_comparison
        out = plot_cer_comparison(SAMPLE_CER_DATA, output_path=tmp_path / "chart_cer.png")
        assert out.exists()
        assert out.suffix == ".png"

    def test_png_not_empty(self, tmp_path):
        """TC-T34-2: PNG 파일이 비어있지 않음"""
        from td3007_report_generator import plot_cer_comparison
        out = plot_cer_comparison(SAMPLE_CER_DATA, output_path=tmp_path / "chart_cer.png")
        assert out.stat().st_size > 0


class TestPlotDegradationCurve:
    """성능 저하 곡선 차트 검증 (TC-T35)"""

    def test_creates_png_file(self, tmp_path):
        """TC-T35-1: PNG 파일 생성"""
        from td3007_report_generator import plot_degradation_curve
        # cer_by_stage: {lib: [cer_stage1, cer_stage2, ...]}
        cer_by_stage = {
            "paddle":    [0.08, 0.15, 0.30, 0.50, 0.75],
            "easy":      [0.10, 0.20, 0.40, 0.60, 0.85],
            "tesseract": [0.18, 0.30, 0.50, 0.70, 0.90],
            "doctr":     [0.15, 0.25, 0.45, 0.65, 0.88],
        }
        out = plot_degradation_curve(
            cer_by_stage, output_path=tmp_path / "chart_degradation.png"
        )
        assert out.exists()
        assert out.suffix == ".png"

    def test_png_not_empty(self, tmp_path):
        """TC-T35-2: PNG 파일이 비어있지 않음"""
        from td3007_report_generator import plot_degradation_curve
        cer_by_stage = {
            "paddle": [0.1, 0.2, 0.3, 0.4, 0.5],
            "easy":   [0.2, 0.3, 0.4, 0.5, 0.6],
        }
        out = plot_degradation_curve(
            cer_by_stage, output_path=tmp_path / "chart_degradation.png"
        )
        assert out.stat().st_size > 0
