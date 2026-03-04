"""
tmp/test_paddle_result.py - PaddleOCR predict() 결과 구조 탐색
"""
import os, sys
os.environ["PADDLE_PDX_DISABLE_MODEL_SOURCE_CHECK"] = "True"
import warnings; warnings.filterwarnings("ignore")
from paddleocr import PaddleOCR
from pathlib import Path

img_path = str(Path("data/04_normal/population_2025_2045_p017_normal.png").resolve())
ocr = PaddleOCR(use_angle_cls=True, lang="korean", enable_mkldnn=False)
raw = ocr.predict(img_path)

sys.stdout.write(f"len(raw)={len(raw)}\n")
r = raw[0]
sys.stdout.write(f"type(r)={type(r)}\n")
attrs = [a for a in dir(r) if not a.startswith("_")]
sys.stdout.write(f"attrs={attrs}\n")

# 주요 속성 확인
for attr in ["json", "boxes", "texts", "scores", "rec_scores", "dt_polys", "rec_texts"]:
    if hasattr(r, attr):
        val = getattr(r, attr)
        sys.stdout.write(f"r.{attr}={str(val)[:200]}\n")
