"""
tmp/run_tax_pipeline.py - tax_policy_2025.pdf 전체 파이프라인
STEP 1: 페이지 선정 (td3009_page_selector)
STEP 2: 이미지 세트 생성 (td3002_image_augmentor)
STEP 3: OCR 실행 (easy + doctr + tesseract)
"""
import sys
import json
import time
import cv2
from pathlib import Path

PROJECT_ROOT = Path(__file__).parent.parent
sys.path.insert(0, str(PROJECT_ROOT / "src"))

PDF_PATH    = PROJECT_ROOT / "data/02_pdf_source/tax_policy_2025.pdf"
PAGES_OUT   = PROJECT_ROOT / "data/output/selected_pages"
NORMAL_DIR  = PROJECT_ROOT / "data/04_normal"
NOISY_DIR   = PROJECT_ROOT / "data/05_noisy"
DISTORT_DIR = PROJECT_ROOT / "data/06_noisy_distorted"
OCR_OUT     = PROJECT_ROOT / "data/output/ocr_results"

from td3009_page_selector import select_pages, extract_selected_pages
from td3002_image_augmentor import add_noise, add_distortion

import easyocr
from doctr.io import DocumentFile
from doctr.models import ocr_predictor
import pytesseract
pytesseract.pytesseract.tesseract_cmd = r'C:\Program Files\Tesseract-OCR\tesseract.exe'

# ─────────────────────────────────────────
# STEP 1: 페이지 선정
# ─────────────────────────────────────────
print("=" * 55)
print("STEP 1: tax_policy_2025.pdf 페이지 선정")
print("=" * 55)

selected = select_pages(PDF_PATH, n_text=6, n_image=2, min_chars=800)
print(f"선정된 페이지: {[s['page_num'] for s in selected]}")

extract_selected_pages(PDF_PATH, selected, PAGES_OUT)
print(f"추출 완료: {PAGES_OUT}")

# 선정된 페이지 목록 (tax 전용)
tax_stems = [PAGES_OUT / f"{PDF_PATH.stem}_p{s['page_num']:03d}" for s in selected]
tax_stems = [p for p in tax_stems if p.with_suffix(".png").exists()]
print(f"유효 페이지: {len(tax_stems)}개")

# ─────────────────────────────────────────
# STEP 2: 이미지 세트 생성
# ─────────────────────────────────────────
print("\n" + "=" * 55)
print("STEP 2: 이미지 세트 생성")
print("=" * 55)

SCALES = [10, 30, 50, 70, 90]

for stem_path in tax_stems:
    img_path = stem_path.with_suffix(".png")
    img = cv2.imread(str(img_path))

    # normal
    NORMAL_DIR.mkdir(parents=True, exist_ok=True)
    cv2.imwrite(str(NORMAL_DIR / f"{stem_path.name}_normal.png"), img)

    # noisy
    NOISY_DIR.mkdir(parents=True, exist_ok=True)
    for scale in SCALES:
        noisy = add_noise(img, scale)
        cv2.imwrite(str(NOISY_DIR / f"{stem_path.name}_noise{scale}.png"), noisy)

    # distorted
    DISTORT_DIR.mkdir(parents=True, exist_ok=True)
    for scale in SCALES:
        distorted = add_distortion(img, scale)
        cv2.imwrite(str(DISTORT_DIR / f"{stem_path.name}_distort{scale}.png"), distorted)

print(f"  normal: {len(tax_stems)}개")
print(f"  noisy: {len(tax_stems) * 5}개")
print(f"  distorted: {len(tax_stems) * 5}개")

# ─────────────────────────────────────────
# STEP 3: OCR 실행
# ─────────────────────────────────────────
print("\n" + "=" * 55)
print("STEP 3: OCR 실행 (3종 라이브러리)")
print("=" * 55)

# 모델 초기화
print("EasyOCR 초기화...")
easy_reader = easyocr.Reader(["ko", "en"], gpu=False)
print("DocTR 초기화...")
doctr_model = ocr_predictor(det_arch="fast_base", reco_arch="crnn_vgg16_bn", pretrained=True)

versions = {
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

# tax 페이지 파일명 필터 (population과 섞이지 않도록)
tax_base = PDF_PATH.stem  # "tax_policy_2025"

for subdir, (src_dir, pattern) in versions.items():
    # tax 파일만 선택
    imgs = sorted(p for p in src_dir.glob(pattern)
                  if p.name.startswith(tax_base))
    if not imgs:
        print(f"[{subdir}] 파일 없음 (건너뜀)")
        continue
    print(f"[{subdir}] {len(imgs)}개 처리 중...")

    for img_path in imgs:
        img = cv2.imread(str(img_path))
        img_rgb = cv2.cvtColor(img, cv2.COLOR_BGR2RGB)

        # EasyOCR
        out_dir = OCR_OUT / "easy" / subdir
        out_dir.mkdir(parents=True, exist_ok=True)
        out_path = out_dir / f"{img_path.stem}.json"
        if not out_path.exists():
            results_e = easy_reader.readtext(img_rgb)
            easy_out = [{"text": t, "confidence": float(c),
                         "bbox": [[int(b[0][0]), int(b[0][1])], [int(b[1][0]), int(b[1][1])],
                                  [int(b[2][0]), int(b[2][1])], [int(b[3][0]), int(b[3][1])]]}
                        for b, t, c in results_e if t.strip()]
            out_path.write_text(json.dumps(easy_out, ensure_ascii=False, indent=2), encoding="utf-8")

        # DocTR
        out_dir = OCR_OUT / "doctr" / subdir
        out_dir.mkdir(parents=True, exist_ok=True)
        out_path = out_dir / f"{img_path.stem}.json"
        if not out_path.exists():
            doc = DocumentFile.from_images([str(img_path)])
            result = doctr_model(doc)
            doctr_out = []
            for page in result.pages:
                for block in page.blocks:
                    for line in block.lines:
                        for word in line.words:
                            doctr_out.append({"text": word.value,
                                              "confidence": float(word.confidence),
                                              "bbox": [[int(word.geometry[0][0] * img.shape[1]),
                                                        int(word.geometry[0][1] * img.shape[0])],
                                                       [int(word.geometry[1][0] * img.shape[1]),
                                                        int(word.geometry[0][1] * img.shape[0])],
                                                       [int(word.geometry[1][0] * img.shape[1]),
                                                        int(word.geometry[1][1] * img.shape[0])],
                                                       [int(word.geometry[0][0] * img.shape[1]),
                                                        int(word.geometry[1][1] * img.shape[0])]]})
            out_path.write_text(json.dumps(doctr_out, ensure_ascii=False, indent=2), encoding="utf-8")

        # Tesseract
        out_dir = OCR_OUT / "tesseract" / subdir
        out_dir.mkdir(parents=True, exist_ok=True)
        out_path = out_dir / f"{img_path.stem}.json"
        if not out_path.exists():
            data = pytesseract.image_to_data(img, output_type=pytesseract.Output.DICT, lang="kor+eng")
            tess_out = []
            for i in range(len(data["text"])):
                conf = int(data["conf"][i])
                text = data["text"][i].strip()
                if conf == -1 or not text:
                    continue
                l, t, w, h = data["left"][i], data["top"][i], data["width"][i], data["height"][i]
                tess_out.append({"text": text, "confidence": conf / 100.0,
                                 "bbox": [[l, t], [l+w, t], [l+w, t+h], [l, t+h]]})
            out_path.write_text(json.dumps(tess_out, ensure_ascii=False, indent=2), encoding="utf-8")

    print(f"  완료")

print("\ntax_policy_2025.pdf 파이프라인 완료")
print(f"OCR 결과: {OCR_OUT}")
