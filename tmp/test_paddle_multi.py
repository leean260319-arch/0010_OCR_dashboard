"""
tmp/test_paddle_multi.py - 다중 predictor 동시 실행 테스트
"""
import os, sys, faulthandler
os.environ["PADDLE_PDX_DISABLE_MODEL_SOURCE_CHECK"] = "True"
faulthandler.enable()
import warnings; warnings.filterwarnings("ignore")

import paddle
import paddle.inference as paddle_infer
from pathlib import Path
import numpy as np
import cv2


def create_pred(model_dir_name, opt_level=0):
    model_dir = Path.home() / f".paddlex/official_models/{model_dir_name}"
    json_models = list(model_dir.glob("inference.json"))
    param_files = list(model_dir.glob("inference.pdiparams"))
    if not json_models or not param_files:
        sys.stdout.write(f"  모델 파일 없음: {model_dir}\n"); sys.stdout.flush()
        return None

    config = paddle_infer.Config(str(json_models[0]), str(param_files[0]))
    config.disable_gpu()
    config.disable_mkldnn()
    config.set_cpu_math_library_num_threads(4)
    if hasattr(config, "enable_new_ir"):
        config.enable_new_ir(True)
    config.set_optimization_level(opt_level)
    config.disable_glog_info()
    predictor = paddle_infer.create_predictor(config)
    sys.stdout.write(f"  {model_dir_name} predictor 생성 완료\n"); sys.stdout.flush()
    return predictor


sys.stdout.write("=== 다중 predictor 테스트 ===\n"); sys.stdout.flush()

# 두 predictor 생성
sys.stdout.write("det predictor 생성 중...\n"); sys.stdout.flush()
det_pred = create_pred("PP-OCRv5_server_det")

sys.stdout.write("rec predictor 생성 중...\n"); sys.stdout.flush()
rec_pred = create_pred("korean_PP-OCRv5_mobile_rec")

# 이미지 로드
img_path = str(Path("data/04_normal/population_2025_2045_p017_normal.png").resolve())
img = cv2.imread(img_path)
h, w = img.shape[:2]

# det 모델 추론
img_r = cv2.resize(img, (960, 960))
img_n = (img_r.astype(np.float32) / 255.0 - 0.5) / 0.5
img_b = np.expand_dims(img_n.transpose(2, 0, 1), 0)

inp = det_pred.get_input_handle(det_pred.get_input_names()[0])
inp.reshape(list(img_b.shape))
inp.copy_from_cpu(img_b)

sys.stdout.write("det predictor.run()...\n"); sys.stdout.flush()
det_pred.run()
sys.stdout.write("det 완료!\n"); sys.stdout.flush()

# rec 모델 더미 추론
rec_inp_names = rec_pred.get_input_names()
sys.stdout.write(f"rec input names: {rec_inp_names}\n"); sys.stdout.flush()
rec_inp = rec_pred.get_input_handle(rec_inp_names[0])
dummy_rec = np.zeros((1, 3, 48, 320), dtype=np.float32)
rec_inp.reshape(list(dummy_rec.shape))
rec_inp.copy_from_cpu(dummy_rec)

sys.stdout.write("rec predictor.run()...\n"); sys.stdout.flush()
rec_pred.run()
sys.stdout.write("rec 완료! 모든 테스트 통과!\n"); sys.stdout.flush()
