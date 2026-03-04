"""
tests/test_pdf_splitter.py - pdf_splitter 모듈 단위 테스트
TC-T03-1~3, TC-T05-1~3
"""
import sys
import pytest
from pathlib import Path

PROJECT_ROOT = Path(__file__).parent.parent
sys.path.insert(0, str(PROJECT_ROOT / "src"))

PDF_A = PROJECT_ROOT / "data/02_pdf_source/tax_policy_2025.pdf"
PDF_B = PROJECT_ROOT / "data/02_pdf_source/population_2025_2045.pdf"


class TestSplitPdfToImages:
    """TC-T03: split_pdf_to_images 테스트"""

    def test_returns_list_of_paths(self, tmp_path):
        """TC-T03-1: 정상 PDF 분할 시 Path 리스트 반환"""
        from td3001_pdf_splitter import split_pdf_to_images
        results = split_pdf_to_images(PDF_A, output_dir=tmp_path, dpi=72, max_pages=2)
        assert isinstance(results, list)
        assert len(results) > 0

    def test_output_filename_convention(self, tmp_path):
        """TC-T03-2: 파일명 규칙 {문서명}_p{N:03d}.png 검증"""
        from td3001_pdf_splitter import split_pdf_to_images
        results = split_pdf_to_images(PDF_A, output_dir=tmp_path, dpi=72, max_pages=2)
        stem = PDF_A.stem
        assert results[0].name == f"{stem}_p001.png"
        if len(results) > 1:
            assert results[1].name == f"{stem}_p002.png"

    def test_output_is_valid_png(self, tmp_path):
        """TC-T03-3: 출력 파일이 유효한 PNG 형식"""
        from td3001_pdf_splitter import split_pdf_to_images
        results = split_pdf_to_images(PDF_A, output_dir=tmp_path, dpi=72, max_pages=1)
        assert results[0].suffix == ".png"
        assert results[0].exists()
        with open(results[0], "rb") as f:
            header = f.read(4)
        assert header == b'\x89PNG'

    def test_pdf_b_chart_heavy(self, tmp_path):
        """TC-T03-4: 차트/이미지 혼합 PDF-B도 정상 분할"""
        from td3001_pdf_splitter import split_pdf_to_images
        results = split_pdf_to_images(PDF_B, output_dir=tmp_path, dpi=72, max_pages=2)
        assert len(results) > 0
        assert all(r.exists() for r in results)


class TestExtractTextPerPage:
    """TC-T05: extract_text_per_page 테스트"""

    def test_returns_dict_with_text(self, tmp_path):
        """TC-T05-1: 텍스트 추출 성공 - dict 반환, 유효 페이지 존재"""
        from td3001_pdf_splitter import extract_text_per_page
        result = extract_text_per_page(PDF_A, output_dir=tmp_path, max_pages=5)
        assert isinstance(result, dict)
        assert len(result) > 0

    def test_filters_short_pages(self, tmp_path):
        """TC-T05-2: min_chars 미만 페이지는 결과에서 제외"""
        from td3001_pdf_splitter import extract_text_per_page
        result = extract_text_per_page(PDF_A, output_dir=tmp_path, min_chars=50)
        for page_num, text in result.items():
            assert len(text) >= 50, f"페이지 {page_num}: {len(text)}자 < 50자"

    def test_saves_txt_files(self, tmp_path):
        """TC-T05-3: .txt 파일 저장 - {문서명}_p{N:03d}.txt 규칙"""
        from td3001_pdf_splitter import extract_text_per_page
        result = extract_text_per_page(PDF_A, output_dir=tmp_path, max_pages=5)
        stem = PDF_A.stem
        for page_num in result.keys():
            txt_file = tmp_path / f"{stem}_p{page_num:03d}.txt"
            assert txt_file.exists(), f"{txt_file.name} 파일 없음"
            content = txt_file.read_text(encoding="utf-8")
            assert len(content) >= 50

    def test_total_chars_above_threshold(self, tmp_path):
        """TC-T05-4: PDF-A 전체 글자 수 15,000자 이상"""
        from td3001_pdf_splitter import extract_text_per_page
        result = extract_text_per_page(PDF_A, output_dir=tmp_path)
        total_chars = sum(len(t) for t in result.values())
        assert total_chars >= 15000, f"총 글자수 {total_chars:,}자 < 15,000자"
