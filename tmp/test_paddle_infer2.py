"""
tmp/test_paddle_infer2.py - Paddle Inference 실제 추론 테스트
"""
import os, sys
os.environ["PADDLE_PDX_DISABLE_MODEL_SOURCE_CHECK"] = "True"
import warnings; warnings.filterwarnings("ignore")

import paddle
import paddle.inference as paddle_infer
from pathlib import Path
import numpy as np
import cv2

sys.stdout.write("시작\n"); sys.stdout.flush()

# PP-OCRv5_server_det 모델로 직접 테스트
model_dir = Path.home() / ".paddlex/official_models/PP-OCRv5_server_det"
model_file = str(model_dir / "inference.json")
params_file = str(model_dir / "inference.pdiparams")

sys.stdout.write(f"모델: {model_file}\n"); sys.stdout.flush()

config = paddle_infer.Config(model_file, params_file)
config.disable_gpu()
config.disable_mkldnn()
config.set_cpu_math_library_num_threads(4)
if hasattr(config, "enable_new_ir"):
    config.enable_new_ir(True)
config.set_optimization_level(0)
config.disable_glog_info()
# enable_memory_optim은 optimization_level=0과 충돌하므로 제외

sys.stdout.write("create_predictor...\n"); sys.stdout.flush()
predictor = paddle_infer.create_predictor(config)
sys.stdout.write("predictor 생성 완료\n"); sys.stdout.flush()

# 더미 입력으로 추론
input_names = predictor.get_input_names()
sys.stdout.write(f"input_names: {input_names}\n"); sys.stdout.flush()

input_handle = predictor.get_input_handle(input_names[0])
sys.stdout.write(f"input shape: {input_handle.shape()}\n"); sys.stdout.flush()

# 이미지 로드 및 전처리 (간단한 더미 데이터)
img = np.ones((1, 3, 960, 608), dtype=np.float32)
input_handle.reshape([1, 3, 960, 608])
input_handle.copy_from_cpu(img)

sys.stdout.write("predictor.run() 호출...\n"); sys.stdout.flush()
predictor.run()
sys.stdout.write("predictor.run() 완료!\n"); sys.stdout.flush()

output_names = predictor.get_output_names()
sys.stdout.write(f"output_names: {output_names}\n"); sys.stdout.flush()
