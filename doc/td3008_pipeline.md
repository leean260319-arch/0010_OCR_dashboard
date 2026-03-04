# td3008_pipeline.md - 소스코드: 파이프라인 오케스트레이션

## 문서 정보
- **문서번호**: td3008
- **분류**: 소스코드 (td3000 시리즈)
- **연결 소스**: src/td3008_pipeline.py
- **작성일**: 2026-02-24

## 문서이력관리

| 버전 | 날짜 | 변경내용 |
|------|------|----------|
| v01 | 2026-02-24 | 초기 생성 |

---

## 모듈 개요

OCR 비교 실험 전체 파이프라인을 순서대로 실행하는 오케스트레이션 모듈.

**실행**: `uv run --no-sync python src/td3008_pipeline.py`

---

## 함수 목록

### run_data_prep(pdf_path, output_base_dir) → dict
- PDF 분할 + GT 추출 + 이미지 세트(normal/noisy/distorted) 생성
- 출력: `{page_images, gt_texts}`

### run_ocr(normal_dir, ocr_results_dir, max_pages=None) → dict
- 정상 이미지에 4종 OCR 라이브러리 실행

### run_validation(pages_dir, gt_dir, output_dir) → dict
- 레이어1 입력 검증 → `input_validation.json` 저장

### run_reports(cer_data, perf_data, v1_cer, v2_cer, v3_cer, output_dir) → dict
- 비교 리포트 CSV/JSON + 차트 생성

### run_full_pipeline(pdf_paths, output_base_dir, max_pages=None)
- 전체 파이프라인 엔트리포인트

---

## 실행 순서

```
run_data_prep → run_validation → run_ocr → run_reports
```

---

## 관련 테스트

`tests/test_pipeline.py` - TC-T36 (5/5 PASS)
