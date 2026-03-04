"""
src/td3008_pipeline.py - OCR 비교 실험 전체 파이프라인 오케스트레이션
버전: v1.0 | 작성일: 2026-02-23

실행 순서:
  1. run_data_prep  - PDF 분할 + GT 추출 + 이미지 세트 생성
  2. run_ocr        - 4종 OCR 라이브러리 실행 (설치된 것만)
  3. run_validation - 레이어1 입력 검증 → input_validation.json
  4. run_reports    - 비교 리포트 + 시각화 차트 생성

사용법:
  uv run --no-sync python src/td3008_pipeline.py
"""
import json
import sys
from pathlib import Path

import cv2

# src 모듈 경로 추가
SRC_DIR = Path(__file__).parent
sys.path.insert(0, str(SRC_DIR))

from td3001_pdf_splitter import split_pdf_to_images, extract_text_per_page
from td3002_image_augmentor import save_normal, generate_noisy_set, generate_distorted_set
from td3003_preprocessor import preprocess
from td3004_multi_ocr_runner import run_all_libs
from td3005_input_validator import validate_inputs, save_report
from td3007_report_generator import (
    generate_comparison_report,
    generate_version_reports,
    plot_cer_comparison,
    plot_degradation_curve,
)

# ---------------------------------------------------------------------------
# 기본 경로
# ---------------------------------------------------------------------------
PROJECT_ROOT = SRC_DIR.parent
DATA_DIR = PROJECT_ROOT / "data"

DIRS = {
    "pdf":         DATA_DIR / "02_pdf_source",
    "pages":       DATA_DIR / "03_pdf_pages",
    "gt":          DATA_DIR / "02_pdf_source" / "text",
    "normal":      DATA_DIR / "04_normal",
    "noisy":       DATA_DIR / "05_noisy",
    "distorted":   DATA_DIR / "06_noisy_distorted",
    "ocr_results": DATA_DIR / "output" / "ocr_results",
    "reports":     DATA_DIR / "output" / "reports",
}


def _ensure_dirs():
    for d in DIRS.values():
        d.mkdir(parents=True, exist_ok=True)


# ---------------------------------------------------------------------------
# Step 1: 데이터 준비 (PDF 분할 + 이미지 세트 생성)
# ---------------------------------------------------------------------------

def run_data_prep(pdf_path: Path, output_base_dir: Path) -> dict:
    """PDF → 페이지 이미지 + GT 텍스트 + 오염/왜곡 이미지 세트 생성.

    Args:
        pdf_path: 입력 PDF 파일 경로
        output_base_dir: 출력 베이스 디렉토리

    Returns:
        {page_images: list[Path], gt_texts: dict[int, str]}
    """
    pdf_path = Path(pdf_path)
    stem = pdf_path.stem

    pages_dir = output_base_dir / "03_pdf_pages" / stem
    gt_dir = output_base_dir / "02_pdf_source" / "text" / stem
    normal_dir = output_base_dir / "04_normal" / stem
    noisy_dir = output_base_dir / "05_noisy" / stem
    distorted_dir = output_base_dir / "06_noisy_distorted" / stem

    print(f"\n[1] PDF 분할: {pdf_path.name}")
    page_images = split_pdf_to_images(pdf_path, pages_dir, dpi=300)
    print(f"    → {len(page_images)}페이지 이미지 생성")

    print(f"[2] GT 텍스트 추출: {pdf_path.name}")
    gt_texts = extract_text_per_page(pdf_path, gt_dir, min_chars=50)
    print(f"    → {len(gt_texts)}페이지 텍스트 추출")

    print(f"[3] 이미지 세트 생성: normal / noisy / distorted")
    for img_path in page_images:
        img = cv2.imread(str(img_path))
        if img is None:
            continue
        page_stem = img_path.stem
        save_normal(img, page_stem, normal_dir)
        generate_noisy_set(img, page_stem, noisy_dir)
        generate_distorted_set(img, page_stem, distorted_dir)
    print(f"    → {len(page_images)}페이지 × 3종 이미지 세트 완성")

    return {"page_images": page_images, "gt_texts": gt_texts}


# ---------------------------------------------------------------------------
# Step 2: OCR 실행
# ---------------------------------------------------------------------------

def run_ocr(
    normal_dir: Path,
    ocr_results_dir: Path,
    max_pages: int | None = None,
) -> dict:
    """정상 이미지에 대해 4종 OCR 라이브러리 실행.

    Args:
        normal_dir: 정상 이미지 디렉토리
        ocr_results_dir: OCR 결과 JSON 저장 디렉토리
        max_pages: 처리할 최대 페이지 수 (None=전체)

    Returns:
        {img_stem: {lib: results}} 딕셔너리
    """
    png_files = sorted(normal_dir.glob("*_normal.png"))
    if max_pages:
        png_files = png_files[:max_pages]

    all_results = {}
    for img_path in png_files:
        img = cv2.imread(str(img_path))
        if img is None:
            continue
        stem = img_path.stem
        print(f"    OCR: {stem}")
        results = run_all_libs(img, img_stem=stem, output_dir=ocr_results_dir)
        all_results[stem] = results

    return all_results


# ---------------------------------------------------------------------------
# Step 3: 입력 검증
# ---------------------------------------------------------------------------

def run_validation(
    pages_dir: Path,
    gt_dir: Path,
    output_dir: Path,
) -> dict:
    """레이어1 입력 검증 및 input_validation.json 저장.

    Returns:
        검증 결과 dict
    """
    result = validate_inputs(pages_dir, gt_dir)
    out = save_report(result, output_dir / "input_validation.json")
    print(f"    input_validation.json → {out}")
    return result


# ---------------------------------------------------------------------------
# Step 4: 리포트 생성
# ---------------------------------------------------------------------------

def run_reports(
    cer_data: dict,
    perf_data: dict,
    v1_cer: dict,
    v2_cer: dict,
    v3_cer: dict,
    output_dir: Path,
) -> dict:
    """비교 리포트 CSV/JSON + 시각화 차트 생성.

    Returns:
        생성된 파일 경로 dict
    """
    csv_path, json_path = generate_comparison_report(cer_data, perf_data, output_dir)
    version_paths = generate_version_reports(v1_cer, v2_cer, v3_cer, output_dir)
    chart_cer = plot_cer_comparison(cer_data, output_dir / "chart_cer_comparison.png")
    chart_deg = plot_degradation_curve(
        {lib: list(d.values()) for lib, d in cer_data.items()},
        output_dir / "chart_degradation_curve.png",
    )
    return {
        "comparison_csv": csv_path,
        "comparison_json": json_path,
        "version_reports": version_paths,
        "chart_cer": chart_cer,
        "chart_degradation": chart_deg,
    }


# ---------------------------------------------------------------------------
# 전체 파이프라인 실행 엔트리포인트
# ---------------------------------------------------------------------------

def run_full_pipeline(
    pdf_paths: list[Path],
    output_base_dir: Path,
    max_pages: int | None = None,
):
    """전체 파이프라인 실행.

    Args:
        pdf_paths: 처리할 PDF 파일 목록
        output_base_dir: 출력 베이스 디렉토리
        max_pages: 페이지 제한 (테스트 시 사용)
    """
    output_base_dir = Path(output_base_dir)

    print("=" * 60)
    print("OCR 비교 실험 파이프라인 시작")
    print("=" * 60)

    all_gt = {}
    for pdf_path in pdf_paths:
        result = run_data_prep(pdf_path, output_base_dir)
        all_gt.update(result["gt_texts"])

    # 입력 검증
    print("\n[4] 입력 검증")
    for pdf_path in pdf_paths:
        stem = Path(pdf_path).stem
        pages_dir = output_base_dir / "03_pdf_pages" / stem
        gt_dir = output_base_dir / "02_pdf_source" / "text" / stem
        reports_dir = output_base_dir / "output" / "reports"
        reports_dir.mkdir(parents=True, exist_ok=True)
        val_result = run_validation(pages_dir, gt_dir, reports_dir)
        print(f"    {stem}: {val_result['valid_pages']}/{val_result['total_pages']} 유효")

    print("\n[5] OCR 실행 (설치된 라이브러리)")
    print("    ※ 실제 OCR 라이브러리 설치 후 run_ocr() 호출 가능")
    print("    ※ 현재는 데이터 준비 단계까지만 실행")

    print("\n" + "=" * 60)
    print("파이프라인 완료 (데이터 준비 단계)")
    print("=" * 60)


if __name__ == "__main__":
    pdf_dir = DIRS["pdf"]
    pdf_files = sorted(pdf_dir.glob("*.pdf"))
    if not pdf_files:
        print("ERROR: data/02_pdf_source/ 에 PDF 파일이 없습니다.")
        sys.exit(1)

    run_full_pipeline(pdf_files, DATA_DIR)
