"""
src/image_augmentor.py - 이미지 오염/변형 세트 생성 모듈
버전: v1.0 | 작성일: 2026-02-23

노이즈/왜곡 파라미터 공식 (PRD 3.5 기준):
  sigma     = scale * 0.6
  sp_ratio  = scale * 0.0004
  spot_r    = int(scale * 0.4)
  rotation  = scale * 0.2 (도)
  offset    = int(scale * 0.6) (px)
  blur_k    = int(scale * 0.18) * 2 + 1 (홀수 커널)
"""
from pathlib import Path
import random
import cv2
import numpy as np

SCALES = [10, 30, 50, 70, 90]


# ---------------------------------------------------------------------------
# 정상 이미지
# ---------------------------------------------------------------------------

def save_normal(img: np.ndarray, stem: str, output_dir: Path | str) -> Path:
    """원본 이미지를 normal 디렉토리에 저장.

    파일명: {stem}_normal.png
    """
    output_dir = Path(output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)
    out = output_dir / f"{stem}_normal.png"
    cv2.imwrite(str(out), img)
    return out


# ---------------------------------------------------------------------------
# 오염 (노이즈)
# ---------------------------------------------------------------------------

def add_noise(img: np.ndarray, scale: int) -> np.ndarray:
    """Gaussian 노이즈 + Salt&Pepper + 얼룩 추가.

    Args:
        img: BGR 이미지 (ndarray)
        scale: 0~100 강도 스케일

    Returns:
        노이즈 추가된 BGR 이미지
    """
    result = img.copy().astype(np.float32)
    h, w = img.shape[:2]

    # Gaussian 노이즈
    sigma = scale * 0.6
    noise = np.random.normal(0, sigma, result.shape).astype(np.float32)
    result = np.clip(result + noise, 0, 255)

    # Salt & Pepper
    sp_ratio = scale * 0.0004
    num_pixels = int(h * w * sp_ratio)
    for _ in range(num_pixels):
        y, x = random.randint(0, h - 1), random.randint(0, w - 1)
        val = 255.0 if random.random() < 0.5 else 0.0
        result[y, x] = val

    # 얼룩 (원형 blob)
    spot_r = max(1, int(scale * 0.4))
    num_spots = max(1, scale // 20)
    for _ in range(num_spots):
        cy, cx = random.randint(0, h - 1), random.randint(0, w - 1)
        intensity = random.uniform(0.3, 0.8)
        mask = np.zeros((h, w), dtype=np.float32)
        cv2.circle(mask, (cx, cy), spot_r, 1.0, -1)
        for c in range(result.shape[2] if result.ndim == 3 else 1):
            if result.ndim == 3:
                result[:, :, c] = result[:, :, c] * (1 - mask * intensity)
            else:
                result = result * (1 - mask * intensity)

    return np.clip(result, 0, 255).astype(np.uint8)


def generate_noisy_set(
    img: np.ndarray,
    stem: str,
    output_dir: Path | str,
    scales: list[int] | None = None,
) -> list[Path]:
    """5단계 오염 이미지 파일 세트 생성.

    파일명: {stem}_noise{scale}.png
    """
    if scales is None:
        scales = SCALES
    output_dir = Path(output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)
    paths: list[Path] = []
    for s in scales:
        noisy = add_noise(img, s)
        out = output_dir / f"{stem}_noise{s}.png"
        cv2.imwrite(str(out), noisy)
        paths.append(out)
    return paths


# ---------------------------------------------------------------------------
# 오염+변형
# ---------------------------------------------------------------------------

def add_distortion(img: np.ndarray, scale: int) -> np.ndarray:
    """노이즈 + 회전 + 원근변환 + 모션블러 조합.

    Args:
        img: BGR 이미지
        scale: 0~100 강도 스케일

    Returns:
        오염+변형 적용된 BGR 이미지
    """
    result = add_noise(img, scale)
    h, w = result.shape[:2]

    # 회전
    angle = scale * 0.2 * random.choice([-1, 1])
    M_rot = cv2.getRotationMatrix2D((w / 2, h / 2), angle, 1.0)
    result = cv2.warpAffine(result, M_rot, (w, h),
                            borderMode=cv2.BORDER_REPLICATE)

    # 원근 변환
    offset = int(scale * 0.6)
    if offset > 0:
        src_pts = np.float32([[0, 0], [w, 0], [w, h], [0, h]])
        dst_pts = np.float32([
            [random.randint(0, offset), random.randint(0, offset)],
            [w - random.randint(0, offset), random.randint(0, offset)],
            [w - random.randint(0, offset), h - random.randint(0, offset)],
            [random.randint(0, offset), h - random.randint(0, offset)],
        ])
        M_per = cv2.getPerspectiveTransform(src_pts, dst_pts)
        result = cv2.warpPerspective(result, M_per, (w, h),
                                     borderMode=cv2.BORDER_REPLICATE)

    # 모션 블러
    blur_k = int(scale * 0.18) * 2 + 1
    blur_k = max(3, blur_k)
    kernel = np.zeros((blur_k, blur_k))
    kernel[blur_k // 2, :] = 1.0 / blur_k
    result = cv2.filter2D(result, -1, kernel)

    return result


def generate_distorted_set(
    img: np.ndarray,
    stem: str,
    output_dir: Path | str,
    scales: list[int] | None = None,
) -> list[Path]:
    """5단계 오염+변형 이미지 파일 세트 생성.

    파일명: {stem}_distort{scale}.png
    """
    if scales is None:
        scales = SCALES
    output_dir = Path(output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)
    paths: list[Path] = []
    for s in scales:
        distorted = add_distortion(img, s)
        out = output_dir / f"{stem}_distort{s}.png"
        cv2.imwrite(str(out), distorted)
        paths.append(out)
    return paths
