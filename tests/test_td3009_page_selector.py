"""
tests/test_td3009_page_selector.py - page_selector 모듈 단위 테스트
TC-T37

PDF 페이지 선정 (텍스트 800자↑ + 이미지/차트 포함 페이지) 및 추출 검증.
실제 PDF 사용 (integration) + 단위 mock 혼합.
"""
import json
import sys
import pytest
from pathlib import Path
from unittest.mock import MagicMock, patch

PROJECT_ROOT = Path(__file__).parent.parent
sys.path.insert(0, str(PROJECT_ROOT / "src"))

PDF_B = PROJECT_ROOT / "data/02_pdf_source/population_2025_2045.pdf"


class TestSelectPages:
    """select_pages 함수 검증 (TC-T37-1~4)"""

    def test_returns_list(self):
        """TC-T37-1: 선정 결과가 리스트"""
        from td3009_page_selector import select_pages
        result = select_pages(PDF_B, n_text=6, n_image=2, min_chars=800)
        assert isinstance(result, list)

    def test_total_count(self):
        """TC-T37-2: 총 8페이지 선정 (6텍스트 + 2이미지)"""
        from td3009_page_selector import select_pages
        result = select_pages(PDF_B, n_text=6, n_image=2, min_chars=800)
        assert len(result) == 8

    def test_page_types(self):
        """TC-T37-3: page_type이 'text' 6개 + 'image' 2개"""
        from td3009_page_selector import select_pages
        result = select_pages(PDF_B, n_text=6, n_image=2, min_chars=800)
        text_pages = [p for p in result if p["page_type"] == "text"]
        image_pages = [p for p in result if p["page_type"] == "image"]
        assert len(text_pages) == 6
        assert len(image_pages) == 2

    def test_text_pages_min_chars(self):
        """TC-T37-4: 텍스트 페이지는 char_count >= 800"""
        from td3009_page_selector import select_pages
        result = select_pages(PDF_B, n_text=6, n_image=2, min_chars=800)
        for p in result:
            if p["page_type"] == "text":
                assert p["char_count"] >= 800, \
                    f"page {p['page_num']}: char_count={p['char_count']} < 800"

    def test_required_keys_in_result(self):
        """TC-T37-5: 반환 dict에 필수 키 포함"""
        from td3009_page_selector import select_pages
        result = select_pages(PDF_B, n_text=6, n_image=2, min_chars=800)
        required = {"page_num", "char_count", "has_images", "page_type"}
        for p in result:
            assert required.issubset(p.keys()), f"누락 키: {required - p.keys()}"

    def test_sorted_by_page_num(self):
        """TC-T37-6: 결과가 페이지 번호 오름차순"""
        from td3009_page_selector import select_pages
        result = select_pages(PDF_B, n_text=6, n_image=2, min_chars=800)
        page_nums = [p["page_num"] for p in result]
        assert page_nums == sorted(page_nums)

    def test_image_pages_have_images(self):
        """TC-T37-7: image 타입 페이지는 has_images=True"""
        from td3009_page_selector import select_pages
        result = select_pages(PDF_B, n_text=6, n_image=2, min_chars=800)
        for p in result:
            if p["page_type"] == "image":
                assert p["has_images"] is True


class TestExtractSelectedPages:
    """extract_selected_pages 함수 검증 (TC-T37-8~10)"""

    def test_creates_txt_and_png(self, tmp_path):
        """TC-T37-8: 각 페이지마다 .txt + .png 파일 생성"""
        from td3009_page_selector import select_pages, extract_selected_pages
        selected = select_pages(PDF_B, n_text=2, n_image=1, min_chars=800)
        results = extract_selected_pages(PDF_B, selected, tmp_path)
        for r in results:
            assert Path(r["text_path"]).exists(), f"txt 없음: {r['text_path']}"
            assert Path(r["image_path"]).exists(), f"png 없음: {r['image_path']}"

    def test_result_count_matches(self, tmp_path):
        """TC-T37-9: 추출 결과 수 == 선정 페이지 수"""
        from td3009_page_selector import select_pages, extract_selected_pages
        selected = select_pages(PDF_B, n_text=2, n_image=1, min_chars=800)
        results = extract_selected_pages(PDF_B, selected, tmp_path)
        assert len(results) == len(selected)

    def test_required_keys_in_extraction(self, tmp_path):
        """TC-T37-10: 추출 결과 dict에 필수 키 포함"""
        from td3009_page_selector import select_pages, extract_selected_pages
        selected = select_pages(PDF_B, n_text=1, n_image=1, min_chars=800)
        results = extract_selected_pages(PDF_B, selected, tmp_path)
        required = {"page_num", "page_type", "char_count", "text_path", "image_path"}
        for r in results:
            assert required.issubset(r.keys())
