"""
tmp/test_paddle_result2.py - predict() 결과 구조 파악
"""
import os, sys
os.environ["PADDLE_PDX_DISABLE_MODEL_SOURCE_CHECK"] = "True"
import warnings; warnings.filterwarnings("ignore")
from paddleocr import PaddleOCR
from pathlib import Path

ocr = PaddleOCR(
    use_doc_orientation_classify=False,
    use_doc_unwarping=False,
    use_textline_orientation=False,
    lang="korean",
    enable_mkldnn=False,
    text_det_limit_side_len=960,
    text_det_limit_type="max",
)

img_path = str(Path("data/04_normal/population_2025_2045_p017_normal.png").resolve())
raw = ocr.predict(img_path)

r = raw[0]
sys.stdout.write(f"type(r): {type(r)}\n")
sys.stdout.write(f"dir(r): {[a for a in dir(r) if not a.startswith('_')]}\n")

# json 속성 확인
if hasattr(r, "json"):
    rj = r.json
    sys.stdout.write(f"r.json type: {type(rj)}\n")
    if isinstance(rj, dict):
        sys.stdout.write(f"r.json keys: {list(rj.keys())}\n")
        res = rj.get("res", {})
        sys.stdout.write(f"r.json['res'] keys: {list(res.keys()) if isinstance(res, dict) else type(res)}\n")
        # 주요 데이터 확인
        for k in ["rec_text", "rec_score", "dt_polys", "dt_scores"]:
            if k in res:
                v = res[k]
                sys.stdout.write(f"  {k}: len={len(v)}, sample={str(v[:2])[:100]}\n")
sys.stdout.flush()
