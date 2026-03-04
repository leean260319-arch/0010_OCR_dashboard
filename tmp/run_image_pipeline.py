"""
tmp/run_image_pipeline.py - 이미지 세트 생성 + OCR 실행 파이프라인
선정 8페이지 → 정상/노이즈/왜곡 이미지 생성 → OCR (easyocr + doctr)
"""
import sys
import json
import time
from pathlib import Path

import cv2
import numpy as np

PROJECT_ROOT = Path(__file__).parent.parent
sys.path.insert(0, str(PROJECT_ROOT / "src"))

SELECTED_DIR = PROJECT_ROOT / "data/output/selected_pages"
NORMAL_DIR   = PROJECT_ROOT / "data/04_normal"
NOISY_DIR    = PROJECT_ROOT / "data/05_noisy"
DISTORT_DIR  = PROJECT_ROOT / "data/06_noisy_distorted"
OCR_OUT      = PROJECT_ROOT / "data/output/ocr_results"

from td3002_image_augmentor import save_normal, generate_noisy_set, generate_distorted_set

# ─────────────────────────────────────────
# STEP 1: 이미지 세트 생성
# ─────────────────────────────────────────
print("=" * 50)
print("STEP 1: 이미지 세트 생성")
print("=" * 50)

png_files = sorted(SELECTED_DIR.glob("*.png"))
print(f"소스 이미지: {len(png_files)}개\n")

for img_path in png_files:
    img = cv2.imread(str(img_path))
    stem = img_path.stem

    # 정상 이미지
    save_normal(img, stem, NORMAL_DIR)

    # 노이즈 이미지 (5단계)
    generate_noisy_set(img, stem, NOISY_DIR)

    # 왜곡 이미지 (5단계)
    generate_distorted_set(img, stem, DISTORT_DIR)

    print(f"  [{stem}] → normal + noise×5 + distort×5 생성 완료")

print(f"\n정상: {len(list(NORMAL_DIR.glob('*.png')))}개")
print(f"노이즈: {len(list(NOISY_DIR.glob('*.png')))}개")
print(f"왜곡: {len(list(DISTORT_DIR.glob('*.png')))}개\n")


# ─────────────────────────────────────────
# STEP 2: OCR 실행 (easyocr + doctr)
# ─────────────────────────────────────────
print("=" * 50)
print("STEP 2: OCR 실행 (easyocr + doctr)")
print("=" * 50)

import easyocr
from doctr.models import ocr_predictor

# easyocr Reader 재사용 (초기화 비용 절감)
print("EasyOCR Reader 초기화...")
reader = easyocr.Reader(["ko", "en"], gpu=False, verbose=False)
print("DocTR predictor 초기화...")
predictor = ocr_predictor(pretrained=True)
print("초기화 완료\n")


def ocr_easy(img):
    raw = reader.readtext(img)
    return [{"text": t, "confidence": float(c), "bbox": [[int(p[0]), int(p[1])] for p in b]}
            for b, t, c in raw]


def ocr_doctr(img):
    h, w = img.shape[:2]
    doc = predictor([img])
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


def save_results(results, lib, img_path_stem, subdir=""):
    """data/output/ocr_results/{lib}/{subdir}/{stem}.json 저장"""
    out_dir = OCR_OUT / lib
    if subdir:
        out_dir = out_dir / subdir
    out_dir.mkdir(parents=True, exist_ok=True)
    out = out_dir / f"{img_path_stem}.json"
    out.write_text(json.dumps(results, ensure_ascii=False, indent=2), encoding="utf-8")
    return out


# 버전별 이미지 매핑
# v1.0: normal (이미 실행됨, 스킵 가능하지만 재실행)
# v2.0: noise30, noise50, distort30, distort50
# v3.0: noise70, noise90, distort70, distort90

versions = {
    "v1": {"dir": NORMAL_DIR,  "pattern": "*_normal.png",    "subdir": "v1_normal"},
    "v2_noise30": {"dir": NOISY_DIR,   "pattern": "*_noise30.png",  "subdir": "v2_noise30"},
    "v2_noise50": {"dir": NOISY_DIR,   "pattern": "*_noise50.png",  "subdir": "v2_noise50"},
    "v2_dist30":  {"dir": DISTORT_DIR, "pattern": "*_distort30.png","subdir": "v2_distort30"},
    "v2_dist50":  {"dir": DISTORT_DIR, "pattern": "*_distort50.png","subdir": "v2_distort50"},
    "v3_noise70": {"dir": NOISY_DIR,   "pattern": "*_noise70.png",  "subdir": "v3_noise70"},
    "v3_noise90": {"dir": NOISY_DIR,   "pattern": "*_noise90.png",  "subdir": "v3_noise90"},
    "v3_dist70":  {"dir": DISTORT_DIR, "pattern": "*_distort70.png","subdir": "v3_distort70"},
    "v3_dist90":  {"dir": DISTORT_DIR, "pattern": "*_distort90.png","subdir": "v3_distort90"},
}

total_processed = 0
for ver_key, cfg in versions.items():
    imgs = sorted(cfg["dir"].glob(cfg["pattern"]))
    print(f"[{ver_key}] {len(imgs)}개 이미지 → OCR 실행")
    for img_path in imgs:
        img = cv2.imread(str(img_path))
        stem = img_path.stem

        # EasyOCR
        results_easy = ocr_easy(img)
        save_results(results_easy, "easy", stem, cfg["subdir"])

        # DocTR
        results_doctr = ocr_doctr(img)
        save_results(results_doctr, "doctr", stem, cfg["subdir"])

        total_processed += 1

    print(f"  완료: easy+doctr × {len(imgs)}개")

print(f"\n총 처리: {total_processed}개 이미지 × 2 라이브러리 = {total_processed*2}개 JSON")
print(f"결과 위치: {OCR_OUT}")
