"""
src/preprocessor.py - OCR 입력용 이미지 전처리 모듈
버전: v1.0 | 작성일: 2026-02-23

전처리 파이프라인:
  1. 그레이스케일 변환
  2. 노이즈 제거 (Gaussian Blur)
  3. 이진화 (Adaptive Threshold)
  4. 대비 강화 (CLAHE)
  5. 리사이징 (장변 1280px)
"""
from pathlib import Path
import cv2
import numpy as np

MAX_LONG_SIDE = 1280


def preprocess(img: np.ndarray) -> np.ndarray:
    """이미지를 OCR 입력용으로 전처리.

    Args:
        img: BGR 또는 그레이스케일 이미지

    Returns:
        전처리된 그레이스케일 이미지 (2D ndarray)
    """
    # 1. 그레이스케일
    if img.ndim == 3:
        gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
    else:
        gray = img.copy()

    # 2. 노이즈 제거
    denoised = cv2.GaussianBlur(gray, (3, 3), 0)

    # 3. 이진화 (Adaptive Threshold)
    binary = cv2.adaptiveThreshold(
        denoised, 255,
        cv2.ADAPTIVE_THRESH_GAUSSIAN_C,
        cv2.THRESH_BINARY,
        blockSize=11, C=2
    )

    # 4. 대비 강화 (CLAHE)
    clahe = cv2.createCLAHE(clipLimit=2.0, tileGridSize=(8, 8))
    enhanced = clahe.apply(binary)

    # 5. 리사이징 (장변 기준 1280px)
    h, w = enhanced.shape
    long_side = max(h, w)
    if long_side > MAX_LONG_SIDE:
        scale = MAX_LONG_SIDE / long_side
        new_w = int(w * scale)
        new_h = int(h * scale)
        enhanced = cv2.resize(enhanced, (new_w, new_h),
                              interpolation=cv2.INTER_AREA)

    return enhanced


def save_preprocessed(
    img: np.ndarray,
    stem: str,
    output_dir: Path | str,
) -> Path:
    """전처리된 이미지를 파일로 저장.

    파일명: {stem}_pre.png

    Args:
        img: 전처리된 그레이스케일 이미지
        stem: 원본 파일명 (확장자 제외)
        output_dir: 출력 디렉토리

    Returns:
        저장된 파일 Path
    """
    output_dir = Path(output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)
    out = output_dir / f"{stem}_pre.png"
    cv2.imwrite(str(out), img)
    return out
