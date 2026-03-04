# td3004_multi_ocr_runner.md - 소스코드: 다중 OCR 라이브러리 실행

## 문서 정보
- **문서번호**: td3004
- **분류**: 소스코드 (td3000 시리즈)
- **연결 소스**: src/td3004_multi_ocr_runner.py
- **작성일**: 2026-02-24

## 문서이력관리

| 버전 | 날짜 | 변경내용 |
|------|------|----------|
| v01 | 2026-02-24 | 초기 생성 |

---

## 모듈 개요

4종 OCR 라이브러리(PaddleOCR, EasyOCR, Tesseract, DocTR)를 공통 인터페이스로 실행.

**의존성**: paddleocr, easyocr, pytesseract, python-doctr (선택적 설치)

**공통 JSON 스키마**:
```json
{"text": str, "confidence": float, "bbox": list, "processing_time_sec": float, "peak_memory_mb": float}
```

---

## 함수 목록

### measure_performance(func) → (result, elapsed_sec, peak_mb)
- time.perf_counter() + tracemalloc으로 시간/메모리 측정

### paddle_ocr(img) → list[dict]
- PaddleOCR 래퍼 (use_angle_cls=True, lang="korean")

### easy_ocr(img) → list[dict]
- EasyOCR 래퍼 (gpu=False, lang=["ko","en"])

### tesseract_ocr(img) → list[dict]
- Tesseract 래퍼 (lang="kor+eng"), confidence ÷100 정규화

### doctr_ocr(img) → list[dict]
- DocTR 래퍼 (pretrained=True), 상대좌표→픽셀 변환

### save_ocr_result(results, lib_name, img_stem, output_dir) → Path
- 저장 경로: `{output_dir}/{lib_name}/{img_stem}.json`

### run_all_libs(img, img_stem, output_dir) → dict[str, list[dict]]
- 4개 라이브러리 순차 실행, 결과 dict 반환

---

## 관련 테스트

`tests/test_multi_ocr_runner.py` - TC-T13~T19 (11/11 PASS)
