"""
tmp/run_new_pdf_pipeline.py - 한국은행 PDF 2종 페이지 선정 + 이미지 세트 생성
버전: v1.0 | 작성일: 2026-03-03

처리 흐름:
  PDF → td3009 페이지 선정(8페이지) → 추출(txt+png) → td3002 이미지 세트 생성
  이미지 세트: normal(1) + noise×5 + distort×5 = 11개 per 페이지

실행: .venv/Scripts/python.exe tmp/run_new_pdf_pipeline.py
"""
import sys
import cv2
from pathlib import Path

PROJECT_ROOT = Path(__file__).parent.parent
sys.path.insert(0, str(PROJECT_ROOT / "src"))

PDF_DIR      = PROJECT_ROOT / "data/02_pdf_source"
SELECTED_DIR = PROJECT_ROOT / "data/output/selected_pages"
NORMAL_DIR   = PROJECT_ROOT / "data/04_normal"
NOISY_DIR    = PROJECT_ROOT / "data/05_noisy"
DISTORT_DIR  = PROJECT_ROOT / "data/06_noisy_distorted"
REPORTS_DIR  = PROJECT_ROOT / "data/output/reports"

from td3009_page_selector import select_pages, extract_selected_pages, save_selection_report
from td3002_image_augmentor import save_normal, generate_noisy_set, generate_distorted_set

TARGET_PDFS = [
    "bok_economic_outlook_2025_02.pdf",
    "bok_financial_stability_2024_12.pdf",
]

for pdf_name in TARGET_PDFS:
    pdf_path = PDF_DIR / pdf_name
    if not pdf_path.exists():
        print(f"[ERROR] PDF 없음: {pdf_path}")
        print("  먼저 download_bok_pdf.py 를 실행하세요.")
        continue

    print(f"\n{'='*60}")
    print(f"PDF: {pdf_name}")
    print(f"{'='*60}")

    # STEP 1: 페이지 선정 (텍스트 6 + 이미지 2)
    print("STEP 1: 페이지 선정 (n_text=6, n_image=2)")
    selected = select_pages(pdf_path, n_text=6, n_image=2, min_chars=800)
    print(f"  선정 {len(selected)}페이지:")
    for p in selected:
        print(f"    p{p['page_num']:03d} [{p['page_type']:5s}] {p['char_count']:,}자")

    # STEP 2: 선정 페이지 추출 (txt + png)
    print(f"STEP 2: 추출 → {SELECTED_DIR.name}/")
    extraction = extract_selected_pages(pdf_path, selected, SELECTED_DIR, dpi=300)

    report_path = REPORTS_DIR / f"page_selection_{pdf_path.stem}.json"
    REPORTS_DIR.mkdir(parents=True, exist_ok=True)
    save_selection_report(selected, extraction, report_path)
    print(f"  선정 리포트: {report_path.name}")

    # STEP 3: 이미지 세트 생성
    print("STEP 3: 이미지 세트 생성 (normal + noise×5 + distort×5)")
    for item in extraction:
        img_path = Path(item["image_path"])
        img = cv2.imread(str(img_path))
        stem = img_path.stem

        save_normal(img, stem, NORMAL_DIR)
        generate_noisy_set(img, stem, NOISY_DIR)
        generate_distorted_set(img, stem, DISTORT_DIR)
        print(f"    {stem}: 11개 완료")

    count = len(extraction)
    print(f"  소계: {count}페이지 × 11 = {count * 11}개 이미지")

print(f"\n{'='*60}")
print("전체 이미지 현황")
print(f"{'='*60}")
print(f"  normal   : {len(list(NORMAL_DIR.glob('*.png')))}개")
print(f"  noisy    : {len(list(NOISY_DIR.glob('*.png')))}개")
print(f"  distorted: {len(list(DISTORT_DIR.glob('*.png')))}개")
print("\n파이프라인 완료")
