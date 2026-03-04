"""
tmp/run_paddle_new_pdfs.py - 한국은행 신규 PDF 이미지 PaddleOCR 실행
버전: v1.0 | 작성일: 2026-03-03

신규 PDF 이미지만 처리 (기존 결과 보존)

실행: .venv_paddle/Scripts/python.exe tmp/run_paddle_new_pdfs.py

패치 내역 (AMD CPU 호환):
  enable_mkldnn=False, text_det_limit_side_len=960
  static_infer.py: optimization_level=0, memory_optim 비활성화
"""
import os
import sys
import json
import warnings
from pathlib import Path

os.environ["PADDLE_PDX_DISABLE_MODEL_SOURCE_CHECK"] = "True"
warnings.filterwarnings("ignore")

PROJECT_ROOT = Path(__file__).parent.parent

NORMAL_DIR  = PROJECT_ROOT / "data/04_normal"
NOISY_DIR   = PROJECT_ROOT / "data/05_noisy"
DISTORT_DIR = PROJECT_ROOT / "data/06_noisy_distorted"
OCR_OUT     = PROJECT_ROOT / "data/output/ocr_results/paddle"

# 신규 PDF stem 필터
NEW_PDF_STEMS = {
    "bok_economic_outlook_2025_02",
    "bok_financial_stability_2024_12",
}


def is_new_pdf(img_path: Path) -> bool:
    return any(img_path.stem.startswith(ns) for ns in NEW_PDF_STEMS)


from paddleocr import PaddleOCR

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
        results.append({"text": text, "confidence": conf, "bbox": bbox})
    return results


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
for subdir, (src_dir, pattern) in VERSIONS.items():
    out_dir = OCR_OUT / subdir
    out_dir.mkdir(parents=True, exist_ok=True)
    imgs = [p for p in sorted(src_dir.glob(pattern)) if is_new_pdf(p)]
    if not imgs:
        continue
    print(f"[{subdir}] {len(imgs)}개 처리 중...")
    sys.stdout.flush()
    for img_path in imgs:
        results = run_paddle(str(img_path))
        out = out_dir / f"{img_path.stem}.json"
        out.write_text(
            json.dumps(results, ensure_ascii=False, indent=2), encoding="utf-8"
        )
        total += 1
    print(f"  완료: {len(imgs)}개")
    sys.stdout.flush()

print(f"\nPaddleOCR 총 {total}개 JSON 생성 완료")
print(f"결과 위치: {OCR_OUT}")
