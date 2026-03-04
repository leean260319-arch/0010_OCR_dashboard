"""
tmp/run_paddle_ocr.py - PaddleOCR 실행 (전체 버전별 이미지)
Python 3.13 venv (.venv_paddle) 에서 실행:
  .venv_paddle/Scripts/python.exe tmp/run_paddle_ocr.py

v1_normal / v2_noise30,50,distort30,50 / v3_noise70,90,distort70,90

패치 내역:
- enable_mkldnn=False, text_det_limit_side_len=960: AMD CPU oneDNN 충돌 및 대형 이미지 세그폴트 방지
- static_infer.py 패치: optimization_level=0, memory_optim 비활성화
- predict() API 사용, r.json["res"] 파싱
"""
import os
import sys
import json
from pathlib import Path

os.environ["PADDLE_PDX_DISABLE_MODEL_SOURCE_CHECK"] = "True"

PROJECT_ROOT = Path(__file__).parent.parent

NORMAL_DIR  = PROJECT_ROOT / "data/04_normal"
NOISY_DIR   = PROJECT_ROOT / "data/05_noisy"
DISTORT_DIR = PROJECT_ROOT / "data/06_noisy_distorted"
OCR_OUT     = PROJECT_ROOT / "data/output/ocr_results/paddle"

import warnings
warnings.filterwarnings("ignore")

from paddleocr import PaddleOCR

# PaddleOCR 초기화 1회만
ocr = PaddleOCR(
    use_textline_orientation=True,
    lang="korean",
    enable_mkldnn=False,
    use_doc_orientation_classify=False,
    use_doc_unwarping=False,
    text_det_limit_side_len=960,
    text_det_limit_type="max",
)


def run_paddle(img_path: str) -> list:
    raw = ocr.predict(img_path)
    results = []
    if not raw:
        return results
    r = raw[0]
    res = r.json.get("res", {}) if hasattr(r, "json") else {}
    rec_texts  = res.get("rec_texts", [])
    rec_scores = res.get("rec_scores", [])
    dt_polys   = res.get("dt_polys", [])

    for i, text in enumerate(rec_texts):
        text = text.strip()
        if not text:
            continue
        conf = float(rec_scores[i]) if i < len(rec_scores) else 0.0
        bbox = [[int(p[0]), int(p[1])] for p in dt_polys[i]] if i < len(dt_polys) else []
        results.append({
            "text": text,
            "confidence": conf,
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
    sys.stdout.flush()
    for img_path in imgs:
        results = run_paddle(str(img_path))
        out = out_dir / f"{img_path.stem}.json"
        out.write_text(json.dumps(results, ensure_ascii=False, indent=2), encoding="utf-8")
        total += 1
    print(f"  완료: {len(imgs)}개")
    sys.stdout.flush()

print(f"\nPaddleOCR 총 {total}개 JSON 생성 완료")
print(f"결과 위치: {OCR_OUT}")
