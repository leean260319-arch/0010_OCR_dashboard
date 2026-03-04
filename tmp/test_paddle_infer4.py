"""
tmp/test_paddle_infer4.py - enable_new_executor + optimization_level=0 테스트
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

model_dir = Path.home() / ".paddlex/official_models/PP-OCRv5_server_det"
model_file = str(model_dir / "inference.json")
params_file = str(model_dir / "inference.pdiparams")

config = paddle_infer.Config(model_file, params_file)
config.disable_gpu()
config.disable_mkldnn()
config.set_cpu_math_library_num_threads(4)
if hasattr(config, "enable_new_ir"):
    config.enable_new_ir(True)
    sys.stdout.write("PIR enabled\n"); sys.stdout.flush()

# enable_new_executor 추가 (static_infer.py 코드와 동일하게)
if hasattr(config, "enable_new_executor"):
    config.enable_new_executor()
    sys.stdout.write("new_executor enabled\n"); sys.stdout.flush()

config.set_optimization_level(0)
sys.stdout.write("optimization_level=0\n"); sys.stdout.flush()
config.disable_glog_info()

sys.stdout.write("create_predictor...\n"); sys.stdout.flush()
predictor = paddle_infer.create_predictor(config)
sys.stdout.write("predictor 생성 완료\n"); sys.stdout.flush()

# 실제 이미지 로드 및 전처리
img_path = str(Path("data/04_normal/population_2025_2045_p017_normal.png").resolve())
img = cv2.imread(img_path)
h, w = img.shape[:2]
target_h, target_w = 960, 608
img_resized = cv2.resize(img, (target_w, target_h))
img_normalized = (img_resized.astype(np.float32) / 255.0 - 0.5) / 0.5
img_transposed = img_normalized.transpose(2, 0, 1)
img_batched = np.expand_dims(img_transposed, axis=0)

input_names = predictor.get_input_names()
input_handle = predictor.get_input_handle(input_names[0])
input_handle.reshape(list(img_batched.shape))
input_handle.copy_from_cpu(img_batched)

sys.stdout.write("predictor.run()...\n"); sys.stdout.flush()
predictor.run()
sys.stdout.write("predictor.run() 완료!\n"); sys.stdout.flush()

output = predictor.get_output_handle(predictor.get_output_names()[0]).copy_to_cpu()
sys.stdout.write(f"output shape: {output.shape}\n"); sys.stdout.flush()
