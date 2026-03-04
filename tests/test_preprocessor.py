"""
tests/test_preprocessor.py - preprocessor 모듈 단위 테스트
TC-T11~T12
"""
import sys
import numpy as np
import pytest
from pathlib import Path

PROJECT_ROOT = Path(__file__).parent.parent
sys.path.insert(0, str(PROJECT_ROOT / "src"))

PDF_A = PROJECT_ROOT / "data/02_pdf_source/tax_policy_2025.pdf"


@pytest.fixture(scope="module")
def sample_img():
    """테스트용 샘플 이미지"""
    import fitz
    import cv2
    doc = fitz.open(str(PDF_A))
    mat = fitz.Matrix(72 / 72, 72 / 72)
    pix = doc[0].get_pixmap(matrix=mat)
    doc.close()
    img_bytes = pix.tobytes("png")
    arr = np.frombuffer(img_bytes, dtype=np.uint8)
    return cv2.imdecode(arr, cv2.IMREAD_COLOR)


class TestPreprocess:
    """TC-T11: preprocess 함수 테스트"""

    def test_returns_ndarray(self, sample_img):
        """TC-T11-1: preprocess 반환 타입 ndarray"""
        from td3003_preprocessor import preprocess
        result = preprocess(sample_img)
        assert isinstance(result, np.ndarray)

    def test_output_is_grayscale(self, sample_img):
        """TC-T11-2: 전처리 결과는 그레이스케일 (2D)"""
        from td3003_preprocessor import preprocess
        result = preprocess(sample_img)
        assert result.ndim == 2

    def test_output_size_bounded(self, sample_img):
        """TC-T11-3: 장변 1280px 이하로 리사이징"""
        from td3003_preprocessor import preprocess
        result = preprocess(sample_img)
        assert max(result.shape) <= 1280


class TestSavePreprocessed:
    """TC-T12: save_preprocessed 함수 테스트"""

    def test_saves_png_file(self, tmp_path, sample_img):
        """TC-T12-1: 전처리 결과를 PNG 파일로 저장"""
        from td3003_preprocessor import preprocess, save_preprocessed
        processed = preprocess(sample_img)
        out = save_preprocessed(processed, "test_p001_normal", tmp_path)
        assert out.exists()
        assert out.suffix == ".png"

    def test_filename_convention(self, tmp_path, sample_img):
        """TC-T12-2: 파일명 규칙 {원본파일명}_pre.png"""
        from td3003_preprocessor import preprocess, save_preprocessed
        processed = preprocess(sample_img)
        out = save_preprocessed(processed, "test_p001_normal", tmp_path)
        assert out.name == "test_p001_normal_pre.png"
