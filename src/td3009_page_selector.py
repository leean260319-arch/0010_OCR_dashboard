"""
src/td3009_page_selector.py - PDF 페이지 선정 및 추출 모듈
버전: v1.0 | 작성일: 2026-02-24

기능:
  - PDF 페이지 분석 (텍스트 길이, 이미지 포함 여부)
  - 조건 기반 페이지 선정 (텍스트 800자↑ × n개 + 이미지/차트 포함 × n개)
  - 선정 페이지를 텍스트(.txt) + 이미지(.png)로 추출

선정 기준:
  텍스트 페이지: get_text() 길이 >= min_chars (기본 800자)
  이미지 페이지: get_images() 반환 목록이 비어있지 않음
"""
import json
from pathlib import Path

import fitz  # PyMuPDF


def analyze_pdf_pages(pdf_path: Path | str) -> list[dict]:
    """PDF 전체 페이지를 분석하여 텍스트 길이와 이미지 포함 여부 반환.

    Args:
        pdf_path: PDF 파일 경로

    Returns:
        [{page_num(1-based), char_count, has_images}] 리스트
    """
    pdf_path = Path(pdf_path)
    doc = fitz.open(str(pdf_path))
    pages_info = []

    for i, page in enumerate(doc):
        text = page.get_text()
        char_count = len(text.strip())
        images = page.get_images(full=False)
        has_images = len(images) > 0

        pages_info.append({
            "page_num": i + 1,
            "char_count": char_count,
            "has_images": has_images,
        })

    doc.close()
    return pages_info


def select_pages(
    pdf_path: Path | str,
    n_text: int = 6,
    n_image: int = 2,
    min_chars: int = 800,
) -> list[dict]:
    """PDF에서 조건에 맞는 페이지를 선정.

    선정 우선순위:
      텍스트 페이지: char_count >= min_chars (이미지 없는 페이지 우선, 글자 수 내림차순)
      이미지 페이지: has_images == True (글자 수 내림차순)

    Args:
        pdf_path: PDF 파일 경로
        n_text: 선정할 텍스트 중심 페이지 수 (기본 6)
        n_image: 선정할 이미지/차트 포함 페이지 수 (기본 2)
        min_chars: 텍스트 페이지 최소 글자 수 (기본 800)

    Returns:
        [{page_num, char_count, has_images, page_type}] 리스트 (page_num 오름차순)
    """
    pages_info = analyze_pdf_pages(pdf_path)

    # 텍스트 페이지 후보: 800자 이상이고 이미지 없는 페이지 우선
    text_candidates = [
        p for p in pages_info
        if p["char_count"] >= min_chars and not p["has_images"]
    ]
    # 이미지 없는 후보가 부족하면 이미지 있는 페이지도 포함
    if len(text_candidates) < n_text:
        text_candidates = [p for p in pages_info if p["char_count"] >= min_chars]

    text_candidates.sort(key=lambda x: x["char_count"], reverse=True)

    # 이미지 페이지 후보: 이미지 포함 페이지 (텍스트 50자 이상)
    image_candidates = [
        p for p in pages_info
        if p["has_images"] and p["char_count"] >= 50
    ]
    image_candidates.sort(key=lambda x: x["char_count"], reverse=True)

    # 이미 텍스트 페이지로 선정된 page_num 제외
    selected_text_nums = {p["page_num"] for p in text_candidates[:n_text]}

    # 이미지 후보에서 텍스트 선정 목록과 겹치지 않는 것 우선
    image_unique = [p for p in image_candidates if p["page_num"] not in selected_text_nums]
    image_overlap = [p for p in image_candidates if p["page_num"] in selected_text_nums]
    image_final = (image_unique + image_overlap)[:n_image]

    selected = []
    for p in text_candidates[:n_text]:
        selected.append({**p, "page_type": "text"})
    for p in image_final:
        selected.append({**p, "page_type": "image"})

    # page_num 오름차순 정렬
    selected.sort(key=lambda x: x["page_num"])
    return selected


def extract_selected_pages(
    pdf_path: Path | str,
    selected: list[dict],
    output_dir: Path | str,
    dpi: int = 300,
) -> list[dict]:
    """선정된 페이지를 텍스트(.txt) + 이미지(.png)로 추출.

    파일명 규칙:
      {pdf_stem}_p{page_num:03d}.txt
      {pdf_stem}_p{page_num:03d}.png

    Args:
        pdf_path: PDF 파일 경로
        selected: select_pages() 반환값
        output_dir: 출력 디렉토리
        dpi: 이미지 해상도 (기본 300)

    Returns:
        [{page_num, page_type, char_count, text_path, image_path}] 리스트
    """
    pdf_path = Path(pdf_path)
    output_dir = Path(output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)

    doc = fitz.open(str(pdf_path))
    stem = pdf_path.stem
    results = []

    for info in selected:
        page_idx = info["page_num"] - 1  # 0-based
        page = doc[page_idx]

        # 텍스트 추출
        text = page.get_text()
        txt_path = output_dir / f"{stem}_p{info['page_num']:03d}.txt"
        txt_path.write_text(text, encoding="utf-8")

        # 이미지 변환 (300 DPI)
        mat = fitz.Matrix(dpi / 72, dpi / 72)
        pix = page.get_pixmap(matrix=mat)
        img_path = output_dir / f"{stem}_p{info['page_num']:03d}.png"
        pix.save(str(img_path))

        results.append({
            "page_num": info["page_num"],
            "page_type": info["page_type"],
            "char_count": info["char_count"],
            "text_path": str(txt_path),
            "image_path": str(img_path),
        })

    doc.close()
    return results


def save_selection_report(
    selected: list[dict],
    extraction: list[dict],
    output_path: Path | str,
) -> Path:
    """선정 결과와 추출 결과를 JSON으로 저장.

    Args:
        selected: select_pages() 반환값
        extraction: extract_selected_pages() 반환값
        output_path: 저장 경로

    Returns:
        저장된 파일 Path
    """
    output_path = Path(output_path)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    report = {
        "total_selected": len(selected),
        "text_pages": [p for p in selected if p["page_type"] == "text"],
        "image_pages": [p for p in selected if p["page_type"] == "image"],
        "extraction": extraction,
    }
    output_path.write_text(
        json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    return output_path
