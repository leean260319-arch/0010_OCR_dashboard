"""
tmp/run_tesseract_ocr.py - Tesseract OCR 실행 (전체 버전별 이미지)
v1_normal / v2_noise30,50,distort30,50 / v3_noise70,90,distort70,90
"""
import sys
import json
from pathlib import Path

import cv2
import pytesseract

pytesseract.pytesseract.tesseract_cmd = r'C:\Program Files\Tesseract-OCR\tesseract.exe'

PROJECT_ROOT = Path(__file__).parent.parent
sys.path.insert(0, str(PROJECT_ROOT / "src"))

NORMAL_DIR  = PROJECT_ROOT / "data/04_normal"
NOISY_DIR   = PROJECT_ROOT / "data/05_noisy"
DISTORT_DIR = PROJECT_ROOT / "data/06_noisy_distorted"
OCR_OUT     = PROJECT_ROOT / "data/output/ocr_results/tesseract"
GT_DIR      = PROJECT_ROOT / "data/output/selected_pages"

from td3006_accuracy_evaluator import calc_cer, calc_wer, detect_anomaly

def run_tesseract(img):
    data = pytesseract.image_to_data(
        img, output_type=pytesseract.Output.DICT, lang="kor+eng"
    )
    results = []
    n = len(data["text"])
    for i in range(n):
        conf = int(data["conf"][i])
        text = data["text"][i].strip()
        if conf == -1 or not text:
            continue
        l, t, w, h = data["left"][i], data["top"][i], data["width"][i], data["height"][i]
        bbox = [[l, t], [l+w, t], [l+w, t+h], [l, t+h]]
        results.append({
            "text": text,
            "confidence": conf / 100.0,
            "bbox": bbox,
        })
    return results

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

total = 0
for subdir, (src_dir, pattern) in versions.items():
    out_dir = OCR_OUT / subdir
    out_dir.mkdir(parents=True, exist_ok=True)
    imgs = sorted(src_dir.glob(pattern))
    print(f"[{subdir}] {len(imgs)}개 처리 중...")
    for img_path in imgs:
        img = cv2.imread(str(img_path))
        results = run_tesseract(img)
        out = out_dir / f"{img_path.stem}.json"
        out.write_text(json.dumps(results, ensure_ascii=False, indent=2), encoding="utf-8")
        total += 1
    print(f"  완료: {len(imgs)}개")

print(f"\nTesseract 총 {total}개 JSON 생성 완료")
print(f"결과 위치: {OCR_OUT}")
