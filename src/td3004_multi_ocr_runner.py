"""
src/multi_ocr_runner.py - 다중 OCR 라이브러리 실행 모듈
버전: v1.0 | 작성일: 2026-02-23

지원 라이브러리: PaddleOCR, EasyOCR, Tesseract, DocTR
공통 JSON 스키마: {text, confidence, bbox, processing_time_sec, peak_memory_mb}
"""

import json
import time
import tracemalloc
from pathlib import Path

import numpy as np
import cv2

# 선택적 의존성 (테스트 환경에서는 mock으로 대체)
PaddleOCR = None
try:
    from paddleocr import PaddleOCR as _PaddleOCR
    import paddle

    PaddleOCR = _PaddleOCR
except Exception:
    pass

easyocr = None
try:
    import easyocr as _easyocr

    easyocr = _easyocr
except Exception:
    pass

pytesseract = None
try:
    import pytesseract as _pytesseract

    pytesseract = _pytesseract
    # Tesseract 경로가 환경변수에 없을 경우 직접 지정
    import os

    if "TESSERACT_CMD" in os.environ:
        pytesseract.pytesseract.tesseract_cmd = os.environ["TESSERACT_CMD"]
    elif os.name == "nt":  # Windows
        default_tesseract = r"C:\Program Files\Tesseract-OCR\tesseract.exe"
        if os.path.exists(default_tesseract):
            pytesseract.pytesseract.tesseract_cmd = default_tesseract
except Exception:
    pass

ocr_predictor = None
try:
    from doctr.models import ocr_predictor as _ocr_predictor

    ocr_predictor = _ocr_predictor
except Exception:
    pass

easyocr = None
try:
    import easyocr as _easyocr

    easyocr = _easyocr
except Exception:
    pass

pytesseract = None
try:
    import pytesseract as _pytesseract

    pytesseract = _pytesseract
except Exception:
    pass

ocr_predictor = None
try:
    from doctr.models import ocr_predictor as _ocr_predictor

    ocr_predictor = _ocr_predictor
except Exception:
    pass


def measure_performance(func) -> tuple:
    """함수 실행 시간과 피크 메모리를 측정.

    Args:
        func: 인자 없는 callable

    Returns:
        (result, elapsed_sec, peak_mb)
    """
    tracemalloc.start()
    t0 = time.perf_counter()
    result = func()
    elapsed = time.perf_counter() - t0
    _, peak = tracemalloc.get_traced_memory()
    tracemalloc.stop()
    peak_mb = peak / (1024 * 1024)
    return result, elapsed, peak_mb


def paddle_ocr(img: np.ndarray) -> list[dict]:
    """PaddleOCR로 이미지에서 텍스트 추출.

    Returns:
        공통 스키마 dict 리스트
    """
    if PaddleOCR is None:
        raise ImportError(
            "PaddleOCR not installed. Run: pip install paddlepaddle paddleocr"
        )

    def _run():
        paddle = PaddleOCR(use_angle_cls=True, lang="korean")
        return paddle.predict(img)

    raw, elapsed, peak_mb = measure_performance(_run)

    results = []
    for item in raw or []:
        bbox, (text, conf) = item
        results.append(
            {
                "text": text,
                "confidence": float(conf),
                "bbox": bbox,
                "processing_time_sec": elapsed,
                "peak_memory_mb": peak_mb,
            }
        )
    return results


def easy_ocr(img: np.ndarray) -> list[dict]:
    """EasyOCR로 이미지에서 텍스트 추출.

    Returns:
        공통 스키마 dict 리스트
    """
    if easyocr is None:
        raise ImportError("EasyOCR not installed. Run: pip install easyocr")

    def _run():
        reader = easyocr.Reader(["ko", "en"], gpu=False)
        return reader.readtext(img)

    raw, elapsed, peak_mb = measure_performance(_run)

    results = []
    for bbox, text, conf in raw or []:
        # Convert numpy types to Python native types for JSON serialization
        bbox_int = [[int(point[0]), int(point[1])] for point in bbox]
        results.append(
            {
                "text": str(text),
                "confidence": float(conf),
                "bbox": bbox_int,
                "processing_time_sec": float(elapsed),
                "peak_memory_mb": float(peak_mb),
            }
        )
    return results


def tesseract_ocr(img: np.ndarray) -> list[dict]:
    """Tesseract OCR로 이미지에서 텍스트 추출.

    Returns:
        공통 스키마 dict 리스트
    """
    if pytesseract is None:
        raise ImportError("pytesseract not installed. Run: pip install pytesseract")

    def _run():
        return pytesseract.image_to_data(
            img, output_type=pytesseract.Output.DICT, lang="kor+eng"
        )

    data, elapsed, peak_mb = measure_performance(_run)

    results = []
    n = len(data["text"])
    for i in range(n):
        conf = int(data["conf"][i])
        text = data["text"][i].strip()
        if conf == -1 or not text:
            continue
        l = int(data["left"][i])
        t = int(data["top"][i])
        w = int(data["width"][i])
        h = int(data["height"][i])
        bbox = [[l, t], [l + w, t], [l + w, t + h], [l, t + h]]
        results.append(
            {
                "text": str(text),
                "confidence": float(conf) / 100.0,
                "bbox": bbox,
                "processing_time_sec": float(elapsed),
                "peak_memory_mb": float(peak_mb),
            }
        )
    return results


def doctr_ocr(img: np.ndarray) -> list[dict]:
    """DocTR로 이미지에서 텍스트 추출.

    Returns:
        공통 스키마 dict 리스트
    """
    if ocr_predictor is None:
        raise ImportError("DocTR not installed. Run: pip install python-doctr")

    # DocTR expects 3-channel RGB image, convert if grayscale
    if len(img.shape) == 2:
        # Grayscale to RGB
        img = cv2.cvtColor(img, cv2.COLOR_GRAY2RGB)
    elif len(img.shape) == 3 and img.shape[2] == 4:
        # RGBA to RGB
        img = cv2.cvtColor(img, cv2.COLOR_RGBA2RGB)

    h, w = img.shape[:2]

    def _run():
        predictor = ocr_predictor(pretrained=True)
        return predictor([img])

    doc, elapsed, peak_mb = measure_performance(_run)

    results = []
    for page in doc.pages:
        for block in page.blocks:
            for line in block.lines:
                for word in line.words:
                    (x1, y1), (x2, y2) = word.geometry
                    bbox = [
                        [int(x1 * w), int(y1 * h)],
                        [int(x2 * w), int(y1 * h)],
                        [int(x2 * w), int(y2 * h)],
                        [int(x1 * w), int(y2 * h)],
                    ]
                    results.append(
                        {
                            "text": str(word.value),
                            "confidence": float(word.confidence),
                            "bbox": bbox,
                            "processing_time_sec": float(elapsed),
                            "peak_memory_mb": float(peak_mb),
                        }
                    )
    return results


def save_ocr_result(
    results: list[dict],
    lib_name: str,
    img_stem: str,
    output_dir: Path | str,
) -> Path:
    """{output_dir}/{lib_name}/{img_stem}.json 에 OCR 결과 저장.

    Returns:
        저장된 파일 Path
    """
    output_dir = Path(output_dir)
    lib_dir = output_dir / lib_name
    lib_dir.mkdir(parents=True, exist_ok=True)
    out = lib_dir / f"{img_stem}.json"
    out.write_text(json.dumps(results, ensure_ascii=False, indent=2), encoding="utf-8")
    return out


def run_all_libs(
    img: np.ndarray,
    img_stem: str,
    output_dir: Path | str,
) -> dict[str, list[dict]]:
    """4개 OCR 라이브러리를 순차 실행하고 결과를 저장 후 반환.

    Returns:
        {lib_name: results_list} 딕셔너리
    """
    output_dir = Path(output_dir)
    runners = {
        "paddle": paddle_ocr,
        "easy": easy_ocr,
        "tesseract": tesseract_ocr,
        "doctr": doctr_ocr,
    }
    results = {}
    for lib_name, func in runners.items():
        lib_results = func(img)
        save_ocr_result(
            lib_results, lib_name=lib_name, img_stem=img_stem, output_dir=output_dir
        )
        results[lib_name] = lib_results
    return results
