"""
src/input_validator.py - 레이어1 입력 검증 모듈
버전: v1.0 | 작성일: 2026-02-23

검증 항목:
  1. 이미지 파일 존재 여부
  2. GT 텍스트 파일 존재 여부
  3. 이미지 해상도 기준 (최소 640x480)
  4. GT 글자 수 (페이지당 50자 이상)
"""
import json
from pathlib import Path

import cv2


MIN_CHARS = 50
MIN_WIDTH = 640
MIN_HEIGHT = 480


def validate_inputs(
    pages_dir: Path | str,
    gt_dir: Path | str,
    min_chars: int = MIN_CHARS,
    min_width: int = MIN_WIDTH,
    min_height: int = MIN_HEIGHT,
) -> dict:
    """이미지 페이지와 GT 텍스트 디렉토리를 검증.

    Args:
        pages_dir: PNG 이미지 디렉토리
        gt_dir: .txt ground truth 디렉토리
        min_chars: GT 최소 글자 수 기준
        min_width: 이미지 최소 너비
        min_height: 이미지 최소 높이

    Returns:
        {total_pages, valid_pages, excluded_pages, validation_passed}
    """
    pages_dir = Path(pages_dir)
    gt_dir = Path(gt_dir)

    png_files = sorted(pages_dir.glob("*.png"))
    excluded = []
    valid = 0

    for img_path in png_files:
        stem = img_path.stem
        gt_path = gt_dir / f"{stem}.txt"

        # GT 파일 존재 확인
        if not gt_path.exists():
            excluded.append({"page": stem, "reason": "missing_gt"})
            continue

        # GT 글자 수 확인
        text = gt_path.read_text(encoding="utf-8").strip()
        if len(text) < min_chars:
            excluded.append({"page": stem, "reason": "text_too_short"})
            continue

        # 이미지 해상도 확인
        img = cv2.imread(str(img_path))
        if img is None:
            excluded.append({"page": stem, "reason": "image_corrupt"})
            continue

        h, w = img.shape[:2]
        if w < min_width or h < min_height:
            excluded.append({"page": stem, "reason": "resolution_too_low"})
            continue

        valid += 1

    total = len(png_files)
    return {
        "total_pages": total,
        "valid_pages": valid,
        "excluded_pages": excluded,
        "validation_passed": valid > 0,
    }


def save_report(result: dict, output_path: Path | str) -> Path:
    """검증 결과를 JSON 파일로 저장.

    Args:
        result: validate_inputs 반환 dict
        output_path: 저장 경로

    Returns:
        저장된 파일 Path
    """
    output_path = Path(output_path)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(
        json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    return output_path
