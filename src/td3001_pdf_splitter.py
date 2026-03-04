"""
src/pdf_splitter.py - PDF 페이지 분할 및 텍스트 추출 모듈
버전: v1.0 | 작성일: 2026-02-23
"""
from pathlib import Path
import fitz  # pymupdf


def split_pdf_to_images(
    pdf_path: Path | str,
    output_dir: Path | str,
    dpi: int = 300,
    max_pages: int | None = None,
) -> list[Path]:
    """PDF를 페이지별 PNG 이미지로 분할 저장.

    파일명 규칙: {문서명}_p{N:03d}.png

    Args:
        pdf_path: PDF 파일 경로
        output_dir: 출력 디렉토리
        dpi: 해상도 (기본 300 DPI)
        max_pages: 최대 처리 페이지 수 (None=전체)

    Returns:
        생성된 PNG 파일 Path 리스트 (페이지 순서)
    """
    pdf_path = Path(pdf_path)
    output_dir = Path(output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)

    stem = pdf_path.stem
    mat = fitz.Matrix(dpi / 72, dpi / 72)
    saved: list[Path] = []

    doc = fitz.open(str(pdf_path))
    total = len(doc) if max_pages is None else min(len(doc), max_pages)

    for i in range(total):
        page = doc[i]
        pix = page.get_pixmap(matrix=mat)
        out_path = output_dir / f"{stem}_p{i + 1:03d}.png"
        pix.save(str(out_path))
        saved.append(out_path)

    doc.close()
    return saved


def extract_text_per_page(
    pdf_path: Path | str,
    output_dir: Path | str,
    min_chars: int = 50,
    max_pages: int | None = None,
) -> dict[int, str]:
    """PDF 텍스트 레이어에서 페이지별 ground truth 텍스트 추출 및 저장.

    파일명 규칙: {문서명}_p{N:03d}.txt
    min_chars 미만 페이지는 결과에서 제외.

    Args:
        pdf_path: PDF 파일 경로
        output_dir: 텍스트 파일 출력 디렉토리
        min_chars: 최소 글자 수 필터 (기본 50)
        max_pages: 최대 처리 페이지 수 (None=전체)

    Returns:
        {페이지번호(1-based): 텍스트} dict (min_chars 이상인 페이지만)
    """
    pdf_path = Path(pdf_path)
    output_dir = Path(output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)

    stem = pdf_path.stem
    result: dict[int, str] = {}

    doc = fitz.open(str(pdf_path))
    total = len(doc) if max_pages is None else min(len(doc), max_pages)

    for i in range(total):
        text = doc[i].get_text().strip()
        if len(text) < min_chars:
            continue
        page_num = i + 1
        result[page_num] = text
        txt_path = output_dir / f"{stem}_p{page_num:03d}.txt"
        txt_path.write_text(text, encoding="utf-8")

    doc.close()
    return result
