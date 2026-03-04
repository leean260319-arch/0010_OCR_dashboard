"""
tests/test_page_classifier.py - td3010_page_classifier 단위 테스트
TC-P01~P07

실제 PDF 파일 사용 (data/02_pdf_source/).
page_num은 1-based (파일명 p017 → 17).
"""
import sys
import pytest
from pathlib import Path

PROJECT_ROOT = Path(__file__).parent.parent
PDF_DIR = PROJECT_ROOT / "data/02_pdf_source"
sys.path.insert(0, str(PROJECT_ROOT / "src"))

POP_PDF = PDF_DIR / "population_2025_2045.pdf"
TAX_PDF = PDF_DIR / "tax_policy_2025.pdf"

pytestmark = pytest.mark.skipif(
    not POP_PDF.exists() or not TAX_PDF.exists(),
    reason="PDF 파일 없음"
)


class TestDetectChartPage:
    """차트/표 페이지 감지 검증 (TC-P01~P05)"""

    def test_normal_page_not_chart(self):
        """TC-P01: 정상 본문 페이지 → is_chart_or_table=False"""
        from td3010_page_classifier import detect_chart_page
        result = detect_chart_page(POP_PDF, page_num=17)
        assert result["is_chart_or_table"] is False

    def test_chart_page_detected_p119(self):
        """TC-P02: 수치표 페이지 p119 → is_chart_or_table=True"""
        from td3010_page_classifier import detect_chart_page
        result = detect_chart_page(POP_PDF, page_num=119)
        assert result["is_chart_or_table"] is True

    def test_chart_page_detected_p120(self):
        """TC-P03: 수치표 페이지 p120 → is_chart_or_table=True"""
        from td3010_page_classifier import detect_chart_page
        result = detect_chart_page(POP_PDF, page_num=120)
        assert result["is_chart_or_table"] is True

    def test_table_page_detected_p116(self):
        """TC-P04: tax_policy 통계표 p116 → is_chart_or_table=True"""
        from td3010_page_classifier import detect_chart_page
        result = detect_chart_page(TAX_PDF, page_num=116)
        assert result["is_chart_or_table"] is True

    def test_text_heavy_page_not_chart(self):
        """TC-P05: 텍스트 위주 tax_policy 본문 → is_chart_or_table=False"""
        from td3010_page_classifier import detect_chart_page
        result = detect_chart_page(TAX_PDF, page_num=8)
        assert result["is_chart_or_table"] is False

    def test_returns_required_keys(self):
        """TC-P06: 반환 dict에 필수 키 포함"""
        from td3010_page_classifier import detect_chart_page
        result = detect_chart_page(POP_PDF, page_num=17)
        required = {"is_chart_or_table", "thin_line_count",
                    "image_count", "drawing_count", "reason"}
        assert required.issubset(result.keys())

    def test_borderline_page_p096(self):
        """TC-P07: 얇은선 9개 p096 → False (임계값 20 미만)"""
        from td3010_page_classifier import detect_chart_page
        result = detect_chart_page(POP_PDF, page_num=96)
        assert result["is_chart_or_table"] is False
        assert result["thin_line_count"] < 20
