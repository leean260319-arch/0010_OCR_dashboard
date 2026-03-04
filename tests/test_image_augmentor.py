"""
tests/test_image_augmentor.py - image_augmentor 모듈 단위 테스트
TC-T06~T10
"""
import sys
import numpy as np
import pytest
from pathlib import Path

PROJECT_ROOT = Path(__file__).parent.parent
sys.path.insert(0, str(PROJECT_ROOT / "src"))

PDF_A = PROJECT_ROOT / "data/02_pdf_source/tax_policy_2025.pdf"
SCALES = [10, 30, 50, 70, 90]


@pytest.fixture(scope="module")
def sample_page_img():
    """테스트용 샘플 이미지 (PDF 1페이지 -> numpy array)"""
    import fitz
    doc = fitz.open(str(PDF_A))
    mat = fitz.Matrix(72 / 72, 72 / 72)
    pix = doc[0].get_pixmap(matrix=mat)
    doc.close()
    import cv2
    import numpy as np
    img_bytes = pix.tobytes("png")
    arr = np.frombuffer(img_bytes, dtype=np.uint8)
    return cv2.imdecode(arr, cv2.IMREAD_COLOR)


class TestNormalImageSet:
    """TC-T06: 정상 이미지 세트 생성"""

    def test_copy_to_normal_dir(self, tmp_path, sample_page_img):
        """TC-T06-1: 원본 이미지를 normal 디렉토리에 복사"""
        from td3002_image_augmentor import save_normal
        stem = "test_p001"
        out = save_normal(sample_page_img, stem, tmp_path)
        assert out.exists()
        assert out.name == f"{stem}_normal.png"

    def test_normal_image_unchanged(self, tmp_path, sample_page_img):
        """TC-T06-2: 정상 이미지는 원본과 동일한 크기"""
        from td3002_image_augmentor import save_normal
        out = save_normal(sample_page_img, "test_p001", tmp_path)
        import cv2
        saved = cv2.imread(str(out))
        assert saved.shape == sample_page_img.shape


class TestNoisyImageSet:
    """TC-T07~T08: 오염 이미지 세트 생성"""

    def test_add_noise_returns_array(self, sample_page_img):
        """TC-T07-1: add_noise 반환 타입 ndarray"""
        from td3002_image_augmentor import add_noise
        result = add_noise(sample_page_img, scale=50)
        assert isinstance(result, np.ndarray)
        assert result.shape == sample_page_img.shape

    def test_add_noise_changes_image(self, sample_page_img):
        """TC-T07-2: 노이즈 추가 시 원본과 달라짐"""
        from td3002_image_augmentor import add_noise
        noisy = add_noise(sample_page_img, scale=50)
        assert not np.array_equal(noisy, sample_page_img)

    def test_add_noise_scale_increases_difference(self, sample_page_img):
        """TC-T07-3: 스케일이 클수록 원본과 차이 증가"""
        from td3002_image_augmentor import add_noise
        diff_low = np.mean(np.abs(add_noise(sample_page_img, scale=10).astype(int) - sample_page_img.astype(int)))
        diff_high = np.mean(np.abs(add_noise(sample_page_img, scale=90).astype(int) - sample_page_img.astype(int)))
        assert diff_high > diff_low

    def test_generate_noisy_scales(self, tmp_path, sample_page_img):
        """TC-T08-1: 5단계(10/30/50/70/90) 오염 이미지 파일 생성"""
        from td3002_image_augmentor import generate_noisy_set
        stem = "test_p001"
        paths = generate_noisy_set(sample_page_img, stem, tmp_path)
        assert len(paths) == 5
        for scale, path in zip(SCALES, paths):
            assert path.exists()
            assert path.name == f"{stem}_noise{scale}.png"


class TestDistortedImageSet:
    """TC-T09~T10: 오염+변형 이미지 세트 생성"""

    def test_add_distortion_returns_array(self, sample_page_img):
        """TC-T09-1: add_distortion 반환 타입 ndarray"""
        from td3002_image_augmentor import add_distortion
        result = add_distortion(sample_page_img, scale=50)
        assert isinstance(result, np.ndarray)

    def test_add_distortion_changes_image(self, sample_page_img):
        """TC-T09-2: 변형 시 원본과 달라짐"""
        from td3002_image_augmentor import add_distortion
        distorted = add_distortion(sample_page_img, scale=50)
        assert not np.array_equal(distorted, sample_page_img)

    def test_generate_distorted_scales(self, tmp_path, sample_page_img):
        """TC-T10-1: 5단계(10/30/50/70/90) 오염+변형 이미지 파일 생성"""
        from td3002_image_augmentor import generate_distorted_set
        stem = "test_p001"
        paths = generate_distorted_set(sample_page_img, stem, tmp_path)
        assert len(paths) == 5
        for scale, path in zip(SCALES, paths):
            assert path.exists()
            assert path.name == f"{stem}_distort{scale}.png"
