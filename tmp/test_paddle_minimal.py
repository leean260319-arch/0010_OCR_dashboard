"""
tmp/test_paddle_minimal.py - 최소 단위 PaddleOCR 테스트 (doc orientation/unwarping 비활성화)
"""
import os, sys
os.environ["PADDLE_PDX_DISABLE_MODEL_SOURCE_CHECK"] = "True"
import warnings; warnings.filterwarnings("ignore")
from paddleocr import PaddleOCR
from pathlib import Path

sys.stdout.write("PaddleOCR 초기화 중...\n")
sys.stdout.flush()

# doc orientation, unwarping 비활성화로 모델 수 최소화
ocr = PaddleOCR(
    use_doc_orientation_classify=False,
    use_doc_unwarping=False,
    use_textline_orientation=False,
    lang="korean",
    enable_mkldnn=False,
)
sys.stdout.write("초기화 완료\n")
sys.stdout.flush()

img_path = str(Path("data/04_normal/population_2025_2045_p017_normal.png").resolve())
sys.stdout.write(f"이미지 경로: {img_path}\n")
sys.stdout.flush()

sys.stdout.write("predict 호출 중...\n")
sys.stdout.flush()

raw = ocr.predict(img_path)
sys.stdout.write(f"predict 완료, len={len(raw)}\n")
sys.stdout.flush()

r = raw[0]
sys.stdout.write(f"type(r)={type(r)}\n")
sys.stdout.flush()
