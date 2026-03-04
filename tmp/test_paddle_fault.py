"""
tmp/test_paddle_fault.py - faulthandler로 segfault 위치 추적
"""
import os, sys, faulthandler
os.environ["PADDLE_PDX_DISABLE_MODEL_SOURCE_CHECK"] = "True"
faulthandler.enable()  # segfault 시 스택 트레이스 출력

import warnings; warnings.filterwarnings("ignore")
from paddleocr import PaddleOCR
from pathlib import Path

sys.stdout.write("OCR 초기화 중...\n"); sys.stdout.flush()

ocr = PaddleOCR(
    use_doc_orientation_classify=False,
    use_doc_unwarping=False,
    use_textline_orientation=False,
    lang="korean",
    enable_mkldnn=False,
    text_det_limit_side_len=960,
    text_det_limit_type="max",
)
sys.stdout.write("초기화 완료\n"); sys.stdout.flush()

img_path = str(Path("data/04_normal/population_2025_2045_p017_normal.png").resolve())
sys.stdout.write(f"predict 시작: {img_path}\n"); sys.stdout.flush()

raw = ocr.predict(img_path)
sys.stdout.write(f"predict 완료, len={len(raw)}\n"); sys.stdout.flush()
