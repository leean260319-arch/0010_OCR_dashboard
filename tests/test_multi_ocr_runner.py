"""
tests/test_multi_ocr_runner.py - multi_ocr_runner 모듈 단위 테스트
TC-T13~T18

실제 OCR 라이브러리 호출은 mock으로 격리.
JSON 스키마 / 저장 경로 / 성능 측정 로직 검증.
"""
import json
import sys
import time
import pytest
from pathlib import Path
from unittest.mock import MagicMock, patch

PROJECT_ROOT = Path(__file__).parent.parent
sys.path.insert(0, str(PROJECT_ROOT / "src"))

PDF_A = PROJECT_ROOT / "data/02_pdf_source/tax_policy_2025.pdf"

# 공통 JSON 스키마 필수 필드
REQUIRED_FIELDS = {"text", "confidence", "bbox", "processing_time_sec", "peak_memory_mb"}

# mock OCR 결과 (라이브러리가 반환하는 원시 결과 형태)
MOCK_RESULT = [
    {"text": "안녕하세요", "confidence": 0.95,
     "bbox": [[10, 10], [100, 10], [100, 30], [10, 30]]},
]


def make_mock_img():
    """테스트용 더미 이미지 (numpy array)"""
    import numpy as np
    return np.zeros((100, 100, 3), dtype=np.uint8)


class TestOcrResultSchema:
    """공통 JSON 스키마 검증 (TC-T13~T16)"""

    def test_paddle_result_schema(self, tmp_path):
        """TC-T13-1: PaddleOCR 결과가 공통 스키마 필드 포함"""
        from td3004_multi_ocr_runner import paddle_ocr
        img = make_mock_img()
        with patch("td3004_multi_ocr_runner.PaddleOCR") as MockPaddle:
            instance = MockPaddle.return_value
            instance.ocr.return_value = [
                [[[10, 10], [100, 10], [100, 30], [10, 30]], ("안녕하세요", 0.95)]
            ]
            results = paddle_ocr(img)
        assert isinstance(results, list)
        assert len(results) > 0
        for r in results:
            assert REQUIRED_FIELDS.issubset(r.keys()), f"누락 필드: {REQUIRED_FIELDS - r.keys()}"

    def test_easy_result_schema(self, tmp_path):
        """TC-T14-1: EasyOCR 결과가 공통 스키마 필드 포함"""
        from td3004_multi_ocr_runner import easy_ocr
        img = make_mock_img()
        with patch("td3004_multi_ocr_runner.easyocr") as mock_easyocr:
            reader = MagicMock()
            reader.readtext.return_value = [
                ([[10, 10], [100, 10], [100, 30], [10, 30]], "안녕하세요", 0.95)
            ]
            mock_easyocr.Reader.return_value = reader
            results = easy_ocr(img)
        assert isinstance(results, list)
        assert len(results) > 0
        for r in results:
            assert REQUIRED_FIELDS.issubset(r.keys())

    def test_tesseract_result_schema(self, tmp_path):
        """TC-T15-1: Tesseract 결과가 공통 스키마 필드 포함"""
        from td3004_multi_ocr_runner import tesseract_ocr
        img = make_mock_img()
        mock_data = {
            "text": ["안녕하세요", ""],
            "conf": [95, -1],
            "left": [10, 0], "top": [10, 0],
            "width": [90, 0], "height": [20, 0],
        }
        with patch("td3004_multi_ocr_runner.pytesseract") as mock_tess:
            mock_tess.image_to_data.return_value = mock_data
            results = tesseract_ocr(img)
        assert isinstance(results, list)
        assert len(results) > 0
        for r in results:
            assert REQUIRED_FIELDS.issubset(r.keys())

    def test_doctr_result_schema(self, tmp_path):
        """TC-T16-1: DocTR 결과가 공통 스키마 필드 포함"""
        from td3004_multi_ocr_runner import doctr_ocr
        img = make_mock_img()
        mock_page = MagicMock()
        mock_block = MagicMock()
        mock_line = MagicMock()
        mock_word = MagicMock()
        mock_word.value = "Hello"
        mock_word.confidence = 0.9
        mock_word.geometry = ((0.1, 0.1), (0.5, 0.3))
        mock_line.words = [mock_word]
        mock_block.lines = [mock_line]
        mock_page.blocks = [mock_block]
        mock_doc = MagicMock()
        mock_doc.pages = [mock_page]
        with patch("td3004_multi_ocr_runner.ocr_predictor") as mock_predictor:
            mock_predictor.return_value.return_value = mock_doc
            results = doctr_ocr(img)
        assert isinstance(results, list)
        assert len(results) > 0
        for r in results:
            assert REQUIRED_FIELDS.issubset(r.keys())

    def test_confidence_range(self, tmp_path):
        """TC-T13-2: confidence 값이 0~1 범위"""
        from td3004_multi_ocr_runner import paddle_ocr
        img = make_mock_img()
        with patch("td3004_multi_ocr_runner.PaddleOCR") as MockPaddle:
            instance = MockPaddle.return_value
            instance.ocr.return_value = [
                [[[10, 10], [100, 10], [100, 30], [10, 30]], ("테스트", 0.85)]
            ]
            results = paddle_ocr(img)
        for r in results:
            assert 0.0 <= r["confidence"] <= 1.0


class TestPerformanceMeasure:
    """성능 측정 로직 검증 (TC-T17)"""

    def test_measure_performance_returns_result_and_metrics(self):
        """TC-T17-1: measure_performance가 (결과, 시간, 메모리) 반환"""
        from td3004_multi_ocr_runner import measure_performance

        def dummy_func():
            time.sleep(0.01)
            return [{"text": "test"}]

        result, elapsed, peak_mb = measure_performance(dummy_func)
        assert isinstance(result, list)
        assert elapsed >= 0.01
        assert peak_mb >= 0.0

    def test_measure_performance_time_positive(self):
        """TC-T17-2: 처리 시간이 양수"""
        from td3004_multi_ocr_runner import measure_performance
        result, elapsed, peak_mb = measure_performance(lambda: [])
        assert elapsed >= 0.0
        assert peak_mb >= 0.0


class TestJsonSaving:
    """JSON 저장 로직 검증 (TC-T18)"""

    def test_save_ocr_result_creates_file(self, tmp_path):
        """TC-T18-1: save_ocr_result가 JSON 파일 생성"""
        from td3004_multi_ocr_runner import save_ocr_result
        results = [{"text": "테스트", "confidence": 0.9,
                    "bbox": [[0, 0], [1, 0], [1, 1], [0, 1]],
                    "processing_time_sec": 1.0, "peak_memory_mb": 100.0}]
        out = save_ocr_result(results, lib_name="paddle",
                              img_stem="test_p001", output_dir=tmp_path)
        assert out.exists()
        assert out.suffix == ".json"

    def test_save_ocr_result_path_convention(self, tmp_path):
        """TC-T18-2: 저장 경로 {output_dir}/{lib}/{img_stem}.json"""
        from td3004_multi_ocr_runner import save_ocr_result
        results = []
        out = save_ocr_result(results, lib_name="easy",
                              img_stem="tax_policy_2025_p001_normal",
                              output_dir=tmp_path)
        assert out.parent.name == "easy"
        assert out.name == "tax_policy_2025_p001_normal.json"

    def test_save_ocr_result_valid_json(self, tmp_path):
        """TC-T18-3: 저장된 파일이 유효한 JSON"""
        from td3004_multi_ocr_runner import save_ocr_result
        results = [{"text": "테스트", "confidence": 0.9,
                    "bbox": [[0, 0], [10, 0], [10, 10], [0, 10]],
                    "processing_time_sec": 0.5, "peak_memory_mb": 50.0}]
        out = save_ocr_result(results, lib_name="tesseract",
                              img_stem="test_p001", output_dir=tmp_path)
        data = json.loads(out.read_text(encoding="utf-8"))
        assert isinstance(data, list)
        assert data[0]["text"] == "테스트"


class TestRunAllLibs:
    """run_all_libs 오케스트레이션 검증"""

    def test_run_all_libs_returns_dict(self, tmp_path):
        """run_all_libs가 라이브러리명 키 dict 반환"""
        from td3004_multi_ocr_runner import run_all_libs
        img = make_mock_img()
        mock_results = [{"text": "test", "confidence": 0.9,
                         "bbox": [[0, 0], [1, 0], [1, 1], [0, 1]],
                         "processing_time_sec": 0.1, "peak_memory_mb": 10.0}]
        with patch("td3004_multi_ocr_runner.paddle_ocr", return_value=mock_results), \
             patch("td3004_multi_ocr_runner.easy_ocr", return_value=mock_results), \
             patch("td3004_multi_ocr_runner.tesseract_ocr", return_value=mock_results), \
             patch("td3004_multi_ocr_runner.doctr_ocr", return_value=mock_results):
            result = run_all_libs(img, img_stem="test_p001", output_dir=tmp_path)
        assert set(result.keys()) == {"paddle", "easy", "tesseract", "doctr"}
        for lib_results in result.values():
            assert isinstance(lib_results, list)
