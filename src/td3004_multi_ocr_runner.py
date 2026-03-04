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

# 선택적 의존성 (테스트 환경에서는 mock으로 대체)
try:
    from paddleocr import PaddleOCR
except ImportError:
    PaddleOCR = None

try:
    import easyocr
except ImportError:
    easyocr = None

try:
    import pytesseract
except ImportError:
    pytesseract = None

try:
    from doctr.models import ocr_predictor
except ImportError:
    ocr_predictor = None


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
    def _run():
        paddle = PaddleOCR(use_angle_cls=True, lang="korean", show_log=False)
        return paddle.ocr(img, cls=True)

    raw, elapsed, peak_mb = measure_performance(_run)

    results = []
    for item in (raw or []):
        bbox, (text, conf) = item
        results.append({
            "text": text,
            "confidence": float(conf),
            "bbox": bbox,
            "processing_time_sec": elapsed,
            "peak_memory_mb": peak_mb,
        })
    return results


def easy_ocr(img: np.ndarray) -> list[dict]:
    """EasyOCR로 이미지에서 텍스트 추출.

    Returns:
        공통 스키마 dict 리스트
    """
    def _run():
        reader = easyocr.Reader(["ko", "en"], gpu=False)
        return reader.readtext(img)

    raw, elapsed, peak_mb = measure_performance(_run)

    results = []
    for bbox, text, conf in (raw or []):
        results.append({
            "text": text,
            "confidence": float(conf),
            "bbox": bbox,
            "processing_time_sec": elapsed,
            "peak_memory_mb": peak_mb,
        })
    return results


def tesseract_ocr(img: np.ndarray) -> list[dict]:
    """Tesseract OCR로 이미지에서 텍스트 추출.

    Returns:
        공통 스키마 dict 리스트
    """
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
        l, t, w, h = data["left"][i], data["top"][i], data["width"][i], data["height"][i]
        bbox = [[l, t], [l + w, t], [l + w, t + h], [l, t + h]]
        results.append({
            "text": text,
            "confidence": conf / 100.0,
            "bbox": bbox,
            "processing_time_sec": elapsed,
            "peak_memory_mb": peak_mb,
        })
    return results


def doctr_ocr(img: np.ndarray) -> list[dict]:
    """DocTR로 이미지에서 텍스트 추출.

    Returns:
        공통 스키마 dict 리스트
    """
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
                    results.append({
                        "text": word.value,
                        "confidence": float(word.confidence),
                        "bbox": bbox,
                        "processing_time_sec": elapsed,
                        "peak_memory_mb": peak_mb,
                    })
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
        save_ocr_result(lib_results, lib_name=lib_name, img_stem=img_stem, output_dir=output_dir)
        results[lib_name] = lib_results
    return results
