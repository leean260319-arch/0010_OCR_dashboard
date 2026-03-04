"""
tmp/run_ocr_selected.py - 선정 8페이지 OCR 실행 스크립트
설치된 라이브러리만 실행: easyocr, doctr
"""
import sys
import json
from pathlib import Path

import cv2

PROJECT_ROOT = Path(__file__).parent.parent
sys.path.insert(0, str(PROJECT_ROOT / "src"))

PAGES_DIR = PROJECT_ROOT / "data/output/selected_pages"
OUTPUT_DIR = PROJECT_ROOT / "data/output/ocr_results"

# 사용 가능한 라이브러리 확인
available = {}

try:
    import easyocr
    available["easy"] = True
    print("[OK] easyocr 사용 가능")
except ImportError:
    print("[SKIP] easyocr 미설치")

try:
    from doctr.models import ocr_predictor
    available["doctr"] = True
    print("[OK] doctr 사용 가능")
except ImportError:
    print("[SKIP] doctr 미설치")

# PaddleOCR 체크
try:
    from paddleocr import PaddleOCR
    available["paddle"] = True
    print("[OK] paddleocr 사용 가능")
except ImportError:
    print("[SKIP] paddleocr 미설치 (Python 3.14 미지원)")

# Tesseract 체크
try:
    import pytesseract
    pytesseract.get_tesseract_version()
    available["tesseract"] = True
    print("[OK] tesseract 사용 가능")
except Exception:
    print("[SKIP] tesseract 바이너리 미설치")

print(f"\n실행 라이브러리: {list(available.keys())}")
print(f"대상 이미지: {PAGES_DIR}\n")

png_files = sorted(PAGES_DIR.glob("*.png"))
print(f"이미지 파일 수: {len(png_files)}개\n")


def run_easy(img):
    reader = easyocr.Reader(["ko", "en"], gpu=False, verbose=False)
    raw = reader.readtext(img)
    results = []
    for b, t, c in raw:
        # numpy int32 → Python int 변환
        bbox = [[int(pt[0]), int(pt[1])] for pt in b]
        results.append({"text": t, "confidence": float(c), "bbox": bbox})
    return results


def run_doctr(img):
    predictor = ocr_predictor(pretrained=True)
    doc = predictor([img])
    h, w = img.shape[:2]
    results = []
    for page in doc.pages:
        for block in page.blocks:
            for line in block.lines:
                for word in line.words:
                    (x1, y1), (x2, y2) = word.geometry
                    bbox = [[int(x1*w), int(y1*h)], [int(x2*w), int(y1*h)],
                            [int(x2*w), int(y2*h)], [int(x1*w), int(y2*h)]]
                    results.append({"text": word.value, "confidence": float(word.confidence), "bbox": bbox})
    return results


runners = {}
if "easy" in available:
    runners["easy"] = run_easy
if "doctr" in available:
    runners["doctr"] = run_doctr

total = 0
for lib_name, func in runners.items():
    print(f"=== {lib_name} OCR 시작 ===")
    lib_dir = OUTPUT_DIR / lib_name
    lib_dir.mkdir(parents=True, exist_ok=True)
    for img_path in png_files:
        img = cv2.imread(str(img_path))
        out_path = lib_dir / f"{img_path.stem}.json"
        results = func(img)
        out_path.write_text(json.dumps(results, ensure_ascii=False, indent=2), encoding="utf-8")
        print(f"  [{img_path.name}] → {len(results)} items → {out_path.name}")
        total += 1
    print()

print(f"완료: {total}개 파일 처리")
print(f"결과 위치: {OUTPUT_DIR}")
