"""
src/td3010_page_classifier.py - PyMuPDF 기반 차트/표 페이지 감지
버전: v1.0 | 작성일: 2026-02-27

감지 기준:
  - thin_lines: 두께 < THIN_LINE_MAX_THICKNESS pt 인 벡터 선 수
  - image_count: 래스터 이미지 수
  두 기준 중 하나라도 임계값 초과 시 차트/표 페이지로 분류.

실험 근거 (16페이지 기준):
  정상 페이지 thin_lines 최대: 9 (p096)
  차트/표 페이지 thin_lines 최소: 38 (p119)
  → THIN_LINE_THRESHOLD = 20으로 오탐/미탐 0건
"""
from pathlib import Path

import fitz  # PyMuPDF

THIN_LINE_MAX_THICKNESS: int = 8      # pt 미만이면 thin line으로 분류
THIN_LINE_THRESHOLD:     int = 20     # thin_lines >= 이 값이면 차트/표
IMAGE_THRESHOLD:         int = 2      # images >= 이 값이면 차트/표


def detect_chart_page(
    pdf_path: "str | Path",
    page_num: int,
    thin_line_threshold: int = THIN_LINE_THRESHOLD,
    image_threshold: int = IMAGE_THRESHOLD,
) -> dict:
    """PyMuPDF 기반 차트/표 페이지 감지.

    Args:
        pdf_path: PDF 파일 경로
        page_num: 1-based 페이지 번호 (파일명 p017 → 17)
        thin_line_threshold: thin_line_count 임계값 (기본 20)
        image_threshold: 래스터 이미지 수 임계값 (기본 2)

    Returns:
        {
            is_chart_or_table: bool,
            thin_line_count:   int,   # 두께<8pt 벡터 선 수
            image_count:       int,   # 래스터 이미지 수
            drawing_count:     int,   # 전체 drawing 수
            reason:            str,   # 감지 근거
        }
    """
    doc = fitz.open(str(pdf_path))
    page = doc[page_num - 1]  # 1-based → 0-based

    drawings     = page.get_drawings()
    images       = page.get_images(full=True)
    drawing_count = len(drawings)
    image_count   = len(images)

    thin_line_count = sum(
        1 for d in drawings
        if d.get("rect") and
        min(
            abs(d["rect"][2] - d["rect"][0]),
            abs(d["rect"][3] - d["rect"][1])
        ) < THIN_LINE_MAX_THICKNESS
    )

    doc.close()

    reasons = []
    if thin_line_count >= thin_line_threshold:
        reasons.append(f"thin_lines={thin_line_count}>={thin_line_threshold}")
    if image_count >= image_threshold:
        reasons.append(f"images={image_count}>={image_threshold}")

    is_chart = len(reasons) > 0
    reason = ", ".join(reasons) if reasons else "normal"

    return {
        "is_chart_or_table": is_chart,
        "thin_line_count":   thin_line_count,
        "image_count":       image_count,
        "drawing_count":     drawing_count,
        "reason":            reason,
    }


def classify_pages(
    pdf_path: "str | Path",
    page_nums: list[int],
    thin_line_threshold: int = THIN_LINE_THRESHOLD,
    image_threshold: int = IMAGE_THRESHOLD,
) -> dict[int, dict]:
    """여러 페이지를 한 번에 분류 (PDF를 1회만 열어 효율화).

    Args:
        pdf_path: PDF 파일 경로
        page_nums: 1-based 페이지 번호 리스트
        thin_line_threshold: thin_line_count 임계값
        image_threshold: 래스터 이미지 수 임계값

    Returns:
        {page_num: detect_chart_page 결과 dict}
    """
    doc = fitz.open(str(pdf_path))
    results = {}

    for page_num in page_nums:
        page = doc[page_num - 1]
        drawings      = page.get_drawings()
        images        = page.get_images(full=True)
        drawing_count = len(drawings)
        image_count   = len(images)

        thin_line_count = sum(
            1 for d in drawings
            if d.get("rect") and
            min(
                abs(d["rect"][2] - d["rect"][0]),
                abs(d["rect"][3] - d["rect"][1])
            ) < THIN_LINE_MAX_THICKNESS
        )

        reasons = []
        if thin_line_count >= thin_line_threshold:
            reasons.append(f"thin_lines={thin_line_count}>={thin_line_threshold}")
        if image_count >= image_threshold:
            reasons.append(f"images={image_count}>={image_threshold}")

        results[page_num] = {
            "is_chart_or_table": len(reasons) > 0,
            "thin_line_count":   thin_line_count,
            "image_count":       image_count,
            "drawing_count":     drawing_count,
            "reason":            ", ".join(reasons) if reasons else "normal",
        }

    doc.close()
    return results
