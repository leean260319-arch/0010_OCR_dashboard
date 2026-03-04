"""
tmp/run_ocr_new_pdfs.py - 한국은행 신규 PDF 이미지 OCR 3종 실행
버전: v1.0 | 작성일: 2026-03-03

대상 라이브러리: EasyOCR, DocTR, Tesseract
신규 PDF 이미지만 처리 (기존 결과 보존)

실행: .venv/Scripts/python.exe tmp/run_ocr_new_pdfs.py
"""
import sys
import json
import cv2
import pytesseract
from pathlib import Path

pytesseract.pytesseract.tesseract_cmd = r'C:\Program Files\Tesseract-OCR\tesseract.exe'

PROJECT_ROOT = Path(__file__).parent.parent
sys.path.insert(0, str(PROJECT_ROOT / "src"))

NORMAL_DIR  = PROJECT_ROOT / "data/04_normal"
NOISY_DIR   = PROJECT_ROOT / "data/05_noisy"
DISTORT_DIR = PROJECT_ROOT / "data/06_noisy_distorted"
OCR_OUT     = PROJECT_ROOT / "data/output/ocr_results"

# 신규 PDF stem 필터 (한국은행 PDF 2종)
NEW_PDF_STEMS = {
    "bok_economic_outlook_2025_02",
    "bok_financial_stability_2024_12",
}


def is_new_pdf(img_path: Path) -> bool:
    """이미지 파일이 신규 BOK PDF에서 온 것인지 확인."""
    stem = img_path.stem
    return any(stem.startswith(ns) for ns in NEW_PDF_STEMS)


import easyocr
from doctr.models import ocr_predictor

print("EasyOCR 초기화 중...")
reader = easyocr.Reader(["ko", "en"], gpu=False, verbose=False)
print("DocTR 초기화 중...")
predictor = ocr_predictor(pretrained=True)
print("초기화 완료\n")


def run_easy(img) -> list:
    raw = reader.readtext(img)
    return [
        {
            "text": t,
            "confidence": float(c),
            "bbox": [[int(p[0]), int(p[1])] for p in b],
        }
        for b, t, c in raw
    ]


def run_doctr(img) -> list:
    h, w = img.shape[:2]
    doc = predictor([img])
    results = []
    for page in doc.pages:
        for block in page.blocks:
            for line in block.lines:
                for word in line.words:
                    (x1, y1), (x2, y2) = word.geometry
                    bbox = [
                        [int(x1 * w), int(y1 * h)],
                        [int(x2 * w), int(y1 * h)],
                        [int(x2 * w), int(y2 * h)],
                        [int(x1 * w), int(y2 * h)],
                    ]
                    results.append({
                        "text": word.value,
                        "confidence": float(word.confidence),
                        "bbox": bbox,
                    })
    return results


def run_tesseract(img) -> list:
    data = pytesseract.image_to_data(
        img, output_type=pytesseract.Output.DICT, lang="kor+eng"
    )
    results = []
    for i in range(len(data["text"])):
        conf = int(data["conf"][i])
        text = data["text"][i].strip()
        if conf == -1 or not text:
            continue
        l, t, w, h = (
            data["left"][i], data["top"][i],
            data["width"][i], data["height"][i],
        )
        results.append({
            "text": text,
            "confidence": conf / 100.0,
            "bbox": [[l, t], [l + w, t], [l + w, t + h], [l, t + h]],
        })
    return results


RUNNERS = {
    "easy": run_easy,
    "doctr": run_doctr,
    "tesseract": run_tesseract,
}

VERSIONS = {
    "v1_normal":    (NORMAL_DIR,  "*_normal.png"),
    "v2_noise30":   (NOISY_DIR,   "*_noise30.png"),
    "v2_noise50":   (NOISY_DIR,   "*_noise50.png"),
    "v2_distort30": (DISTORT_DIR, "*_distort30.png"),
    "v2_distort50": (DISTORT_DIR, "*_distort50.png"),
    "v3_noise70":   (NOISY_DIR,   "*_noise70.png"),
    "v3_noise90":   (NOISY_DIR,   "*_noise90.png"),
    "v3_distort70": (DISTORT_DIR, "*_distort70.png"),
    "v3_distort90": (DISTORT_DIR, "*_distort90.png"),
}

total = 0
for lib_name, func in RUNNERS.items():
    print(f"{'='*55}")
    print(f"{lib_name} OCR 시작")
    print(f"{'='*55}")
    lib_total = 0
    for subdir, (src_dir, pattern) in VERSIONS.items():
        out_dir = OCR_OUT / lib_name / subdir
        out_dir.mkdir(parents=True, exist_ok=True)
        imgs = [p for p in sorted(src_dir.glob(pattern)) if is_new_pdf(p)]
        if not imgs:
            continue
        print(f"  [{subdir}] {len(imgs)}개 처리 중...")
        for img_path in imgs:
            img = cv2.imread(str(img_path))
            results = func(img)
            out = out_dir / f"{img_path.stem}.json"
            out.write_text(
                json.dumps(results, ensure_ascii=False, indent=2), encoding="utf-8"
            )
            lib_total += 1
        print(f"    완료: {len(imgs)}개")
    print(f"  [{lib_name}] 소계: {lib_total}개\n")
    total += lib_total

print(f"OCR 3종 총 {total}개 JSON 생성 완료")
print(f"결과 위치: {OCR_OUT}")
