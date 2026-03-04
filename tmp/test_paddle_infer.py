"""
tmp/test_paddle_infer.py - Paddle Inference API 직접 테스트 (실제 이미지 추론)
"""
import os, sys
os.environ["PADDLE_PDX_DISABLE_MODEL_SOURCE_CHECK"] = "True"
import warnings; warnings.filterwarnings("ignore")

import paddle
import paddle.inference as paddle_infer
from pathlib import Path
import numpy as np
import cv2

sys.stdout.write("Paddle Inference 테스트 시작\n")
sys.stdout.flush()

# 이미지 로드
img_path = str(Path("data/04_normal/population_2025_2045_p017_normal.png").resolve())
img = cv2.imread(img_path)
sys.stdout.write(f"이미지 shape: {img.shape}\n")
sys.stdout.flush()

# OCR 추론 대신 PaddleOCR predict()를 optimization_level=0으로 호출하는 방법 탐색
# static_infer.py 패치: set_optimization_level(0) 추가

from paddlex.inference.models.common.static_infer import StaticModelInferChain

orig_configure_paddle = None

def patched_configure_paddle(self, model_file, params_file):
    import paddle.inference as paddle_infer
    import paddle
    config = paddle_infer.Config(str(model_file), str(params_file))
    config.disable_gpu()
    config.disable_mkldnn()
    config.set_cpu_math_library_num_threads(4)
    if hasattr(config, "enable_new_ir"):
        config.enable_new_ir(True)
    config.set_optimization_level(0)  # KEY: skip oneDNN optimization passes
    config.disable_glog_info()
    config.enable_memory_optim()
    predictor = paddle_infer.create_predictor(config)
    return predictor

# 패치 적용
for cls_name in dir(paddle.fluid.core):
    pass  # just checking imports work

sys.stdout.write("PaddleOCR 초기화 중...\n")
sys.stdout.flush()

from paddleocr import PaddleOCR
ocr = PaddleOCR(use_angle_cls=True, lang="korean", enable_mkldnn=False)

sys.stdout.write("PaddleOCR 초기화 완료\n")
sys.stdout.flush()

sys.stdout.write("predict 호출...\n")
sys.stdout.flush()

raw = ocr.predict(img_path)
sys.stdout.write(f"predict 완료, len={len(raw)}\n")
sys.stdout.flush()
