# d0003_test.md - OCR 라이브러리 성능 비교 테스트 케이스

## 문서 정보
- **문서번호**: d0003
- **서브프로젝트**: OCR 비교 실험 (SP=00)
- **작성일**: 2026-02-23
- **관련 문서**: d0001_prd.md, d0004_todo.md

## 문서이력관리

| 버전 | 날짜 | 변경내용 |
|------|------|----------|
| v06 | 2026-03-03 | S11 완료: TC-T100~T112 (calc_cer_line_aligned, group_ocr_to_lines) 문서화, 107 PASS |
| v05 | 2026-02-24 | S05 완료: td3009_page_selector TC-T37 추가 (10/10 PASS), 총 97 PASS. Part D 모듈명 td-넘버링 반영 |
| v04 | 2026-02-23 | S04 완료: input_validator, accuracy_evaluator, report_generator TC 추가 (39/39 PASS) |
| v03 | 2026-02-23 | S03 완료: multi_ocr_runner TC 추가 (TC-T13~T18, 11/11 PASS) |
| v02 | 2026-02-23 | S02 완료: image_augmentor, preprocessor TC 추가 (14/14 PASS) |
| v01 | 2026-02-23 | 초기 생성 (oaisdev run) - F01-02 TDD 사이클 시작 |

---

## 1. 개요

이 문서는 OCR 라이브러리 성능 비교 테스트 프로젝트의 테스트 항목과 결과를 정의합니다.

- **테스트 방법론**: TDD (Red→Green→Refactor→Verify)
- **테스트 실행**: `uv run pytest tests/ -v`
- **관련 문서**: `doc/d0001_prd.md`, `doc/d0004_todo.md`

---

# Part A: 에러체크

> **검사 기준**: `v/guide/common_guide.md` (코드 품질, 보안, 성능 표준)

## 테스트 항목

| ID | 검사 항목 | 도구 |
|----|----------|------|
| A1 | Python 문법 오류 | py_compile |
| A2 | 코드 품질 (PEP8) | pylint |
| A3 | 타입 체크 | mypy |
| A4 | 보안 취약점 | 코드 리뷰 |
| A5 | src 모듈 import | import 검사 |

## 실행 결과

| 실행일 | ID | 결과 | 비고 |
|--------|-----|:----:|------|
| - | - | - | (검사 기록 없음) |

**실패 시**: `d0004_todo.md`에 등록

---

# Part B: 시나리오 테스트 (PRD 기반)

> PRD 기능 요구사항(F001~F016)에서 도출

## 테스트 항목

| ID | 시나리오 | 우선순위 | PRD 연결 |
|----|----------|:--------:|---------|
| B1 | PDF 파일을 페이지별 PNG 이미지로 분할 (300 DPI) | P0 | F013 |
| B2 | PDF 텍스트 레이어에서 ground truth 추출 | P0 | F013 |
| B3 | 정상 이미지 세트 생성 (data/04_normal/) | P0 | F014 |
| B4 | 오염 이미지 5단계 생성 (data/05_noisy/) | P0 | F014 |
| B5 | 오염+변형 이미지 5단계 생성 (data/06_noisy_distorted/) | P0 | F014 |
| B6 | PaddleOCR 실행 및 JSON 저장 | P0 | F015 |
| B7 | EasyOCR 실행 및 JSON 저장 | P0 | F015 |
| B8 | Tesseract OCR 실행 및 JSON 저장 | P0 | F015 |
| B9 | DocTR 실행 및 JSON 저장 | P0 | F015 |
| B10 | 라이브러리 x 조건 x 단계 비교 리포트 생성 | P0 | F016 |
| B11 | 레이어1 입력 검증 (input_validation.json) | P1 | - |
| B12 | 레이어2 결과 검증 (CER/WER 계산) | P1 | - |
| B13 | 레이어3 비교 검증 (단조성, t-test) | P1 | - |

## 실행 결과

| 실행일 | ID | 결과 | 비고 |
|--------|-----|:----:|------|
| - | - | - | (테스트 기록 없음) |

**실패 시**: `d0004_todo.md`에 등록

---

# Part C: 단위 테스트 (TDD)

> **TC 규칙**: Task ↔ TC 1:1 매핑 | 파일: `tests/test_{모듈}.py`

## 테스트 항목

| ID | 테스트명 | 파일 | Task | 상태 |
|----|----------|------|------|------|
| TC-T03-1 | split_pdf_to_images - 정상 PDF 분할 시 Path 리스트 반환 | tests/test_pdf_splitter.py | T03 | [x] 완료 |
| TC-T03-2 | split_pdf_to_images - 출력 파일명 규칙 {문서명}_p{N:03d}.png 검증 | tests/test_pdf_splitter.py | T03 | [x] 완료 |
| TC-T03-3 | split_pdf_to_images - 출력 파일이 PNG 형식 | tests/test_pdf_splitter.py | T03 | [x] 완료 |
| TC-T03-4 | split_pdf_to_images - 차트혼합 PDF-B 정상 분할 | tests/test_pdf_splitter.py | T03 | [x] 완료 |
| TC-T05-1 | extract_text_per_page - 텍스트 추출 성공 (dict 반환) | tests/test_pdf_splitter.py | T05 | [x] 완료 |
| TC-T05-2 | extract_text_per_page - 50자 미만 페이지 제외 필터 | tests/test_pdf_splitter.py | T05 | [x] 완료 |
| TC-T05-3 | extract_text_per_page - .txt 파일 저장 검증 | tests/test_pdf_splitter.py | T05 | [x] 완료 |
| TC-T05-4 | extract_text_per_page - 전체 글자수 15,000자 이상 | tests/test_pdf_splitter.py | T05 | [x] 완료 |
| TC-T13-1 | paddle_ocr - 결과가 공통 스키마 필드 포함 | tests/test_multi_ocr_runner.py | T13 | [x] 완료 |
| TC-T13-2 | paddle_ocr - confidence 값이 0~1 범위 | tests/test_multi_ocr_runner.py | T13 | [x] 완료 |
| TC-T14-1 | easy_ocr - 결과가 공통 스키마 필드 포함 | tests/test_multi_ocr_runner.py | T14 | [x] 완료 |
| TC-T15-1 | tesseract_ocr - 결과가 공통 스키마 필드 포함 | tests/test_multi_ocr_runner.py | T15 | [x] 완료 |
| TC-T16-1 | doctr_ocr - 결과가 공통 스키마 필드 포함 | tests/test_multi_ocr_runner.py | T16 | [x] 완료 |
| TC-T17-1 | measure_performance - (결과, 시간, 메모리) 반환 | tests/test_multi_ocr_runner.py | T17 | [x] 완료 |
| TC-T17-2 | measure_performance - 처리 시간이 양수 | tests/test_multi_ocr_runner.py | T17 | [x] 완료 |
| TC-T18-1 | save_ocr_result - JSON 파일 생성 | tests/test_multi_ocr_runner.py | T18 | [x] 완료 |
| TC-T18-2 | save_ocr_result - 저장 경로 {output_dir}/{lib}/{img_stem}.json | tests/test_multi_ocr_runner.py | T18 | [x] 완료 |
| TC-T18-3 | save_ocr_result - 저장된 파일이 유효한 JSON | tests/test_multi_ocr_runner.py | T18 | [x] 완료 |
| TC-T19-1 | run_all_libs - 라이브러리명 키 dict 반환 | tests/test_multi_ocr_runner.py | T19 | [x] 완료 |
| TC-T22-1 | validate_inputs - 반환 dict에 필수 키 포함 | tests/test_input_validator.py | T22 | [x] 완료 |
| TC-T22-2 | validate_inputs - 유효 페이지 카운트 | tests/test_input_validator.py | T22 | [x] 완료 |
| TC-T22-3 | validate_inputs - GT 50자 미만 제외 | tests/test_input_validator.py | T22 | [x] 완료 |
| TC-T22-4 | validate_inputs - GT 파일 없는 페이지 제외 | tests/test_input_validator.py | T22 | [x] 완료 |
| TC-T22-5 | validate_inputs - validation_passed 플래그 | tests/test_input_validator.py | T22 | [x] 완료 |
| TC-T22-6 | validate_inputs - 유효 페이지 없으면 False | tests/test_input_validator.py | T22 | [x] 완료 |
| TC-T22-7 | save_report - JSON 파일 생성 | tests/test_input_validator.py | T22 | [x] 완료 |
| TC-T22-8 | save_report - 저장된 파일이 유효한 JSON | tests/test_input_validator.py | T22 | [x] 완료 |
| TC-T24-1 | calc_cer - 동일 문자열 CER=0.0 | tests/test_accuracy_evaluator.py | T24 | [x] 완료 |
| TC-T24-2 | calc_cer - 1자 삭제 CER=0.2 | tests/test_accuracy_evaluator.py | T24 | [x] 완료 |
| TC-T24-3 | calc_cer - 완전 불일치 CER=1.0 | tests/test_accuracy_evaluator.py | T24 | [x] 완료 |
| TC-T24-4 | calc_cer - 빈 예측 CER=1.0 | tests/test_accuracy_evaluator.py | T24 | [x] 완료 |
| TC-T24-5 | calc_cer - CER 0~1 범위 | tests/test_accuracy_evaluator.py | T24 | [x] 완료 |
| TC-T24-6 | calc_wer - 동일 문장 WER=0.0 | tests/test_accuracy_evaluator.py | T24 | [x] 완료 |
| TC-T24-7 | calc_wer - 1단어 삭제 WER=0.5 | tests/test_accuracy_evaluator.py | T24 | [x] 완료 |
| TC-T24-8 | calc_wer - WER 범위 양수 | tests/test_accuracy_evaluator.py | T24 | [x] 완료 |
| TC-T25-1 | detect_anomaly - confidence=0 30% 초과 | tests/test_accuracy_evaluator.py | T25 | [x] 완료 |
| TC-T25-2 | detect_anomaly - 정상 신뢰도 분포 | tests/test_accuracy_evaluator.py | T25 | [x] 완료 |
| TC-T25-3 | detect_anomaly - 빈 결과 이상 | tests/test_accuracy_evaluator.py | T25 | [x] 완료 |
| TC-T25-4 | detect_anomaly - 평균 confidence<0.2 | tests/test_accuracy_evaluator.py | T25 | [x] 완료 |
| TC-T25-5 | detect_anomaly - 반환 dict 필수 키 | tests/test_accuracy_evaluator.py | T25 | [x] 완료 |
| TC-T27-1 | monotonicity_check - 단조 증가 pass | tests/test_accuracy_evaluator.py | T27 | [x] 완료 |
| TC-T27-2 | monotonicity_check - 단조성 위반 warn | tests/test_accuracy_evaluator.py | T27 | [x] 완료 |
| TC-T28-1 | ttest_libs - 반환 dict 필수 키 | tests/test_accuracy_evaluator.py | T28 | [x] 완료 |
| TC-T28-2 | ttest_libs - p_value 0~1 범위 | tests/test_accuracy_evaluator.py | T28 | [x] 완료 |
| TC-T28-3 | ttest_libs - 명확히 다른 분포 significant | tests/test_accuracy_evaluator.py | T28 | [x] 완료 |
| TC-T28-4 | ttest_libs - Cohen's d 양수 | tests/test_accuracy_evaluator.py | T28 | [x] 완료 |
| TC-T29-1 | detect_threshold_stage - CER>50% 탐지 | tests/test_accuracy_evaluator.py | T29 | [x] 완료 |
| TC-T29-2 | detect_threshold_stage - 임계 없음 None | tests/test_accuracy_evaluator.py | T29 | [x] 완료 |
| TC-T29-3 | detect_threshold_stage - 20%p 급증 탐지 | tests/test_accuracy_evaluator.py | T29 | [x] 완료 |
| TC-T29-4 | detect_threshold_stage - 반환 dict 키 | tests/test_accuracy_evaluator.py | T29 | [x] 완료 |
| TC-T32-1 | generate_comparison_report - CSV+JSON 생성 | tests/test_report_generator.py | T32 | [x] 완료 |
| TC-T32-2 | generate_comparison_report - JSON에 4개 라이브러리 | tests/test_report_generator.py | T32 | [x] 완료 |
| TC-T32-3 | generate_comparison_report - CSV 비어있지 않음 | tests/test_report_generator.py | T32 | [x] 완료 |
| TC-T33-1 | generate_version_reports - v1/v2/v3 CSV 3개 | tests/test_report_generator.py | T33 | [x] 완료 |
| TC-T34-1 | plot_cer_comparison - PNG 파일 생성 | tests/test_report_generator.py | T34 | [x] 완료 |
| TC-T34-2 | plot_cer_comparison - PNG 비어있지 않음 | tests/test_report_generator.py | T34 | [x] 완료 |
| TC-T35-1 | plot_degradation_curve - PNG 파일 생성 | tests/test_report_generator.py | T35 | [x] 완료 |
| TC-T35-2 | plot_degradation_curve - PNG 비어있지 않음 | tests/test_report_generator.py | T35 | [x] 완료 |
| TC-T37-1 | select_pages - 반환 결과가 리스트 | tests/test_td3009_page_selector.py | T37 | [x] 완료 |
| TC-T37-2 | select_pages - 총 8페이지 선정 (6텍스트+2이미지) | tests/test_td3009_page_selector.py | T37 | [x] 완료 |
| TC-T37-3 | select_pages - page_type 'text' 6개 + 'image' 2개 | tests/test_td3009_page_selector.py | T37 | [x] 완료 |
| TC-T37-4 | select_pages - 텍스트 페이지 char_count >= 800 | tests/test_td3009_page_selector.py | T37 | [x] 완료 |
| TC-T37-5 | select_pages - 반환 dict에 필수 키 포함 | tests/test_td3009_page_selector.py | T37 | [x] 완료 |
| TC-T37-6 | select_pages - 결과가 page_num 오름차순 정렬 | tests/test_td3009_page_selector.py | T37 | [x] 완료 |
| TC-T37-7 | select_pages - image 타입 페이지는 has_images=True | tests/test_td3009_page_selector.py | T37 | [x] 완료 |
| TC-T37-8 | extract_selected_pages - 각 페이지마다 .txt+.png 생성 | tests/test_td3009_page_selector.py | T37 | [x] 완료 |
| TC-T37-9 | extract_selected_pages - 추출 결과 수 == 선정 페이지 수 | tests/test_td3009_page_selector.py | T37 | [x] 완료 |
| TC-T37-10 | extract_selected_pages - 반환 dict에 필수 키 포함 | tests/test_td3009_page_selector.py | T37 | [x] 완료 |
| TC-T100 | calc_cer_line_aligned - 동일 텍스트 동일 순서 → CER=0.0 | tests/test_accuracy_evaluator.py | T40 | [x] 완료 |
| TC-T101 | calc_cer_line_aligned - 내용 동일 줄 순서 역전 → CER=0.0 (순서 불일치 해소) | tests/test_accuracy_evaluator.py | T40 | [x] 완료 |
| TC-T102 | calc_cer_line_aligned - 1글자 오류, 총 4자 → CER=0.25 | tests/test_accuracy_evaluator.py | T40 | [x] 완료 |
| TC-T103 | calc_cer_line_aligned - Pred에 GT 없는 줄 추가 → GT 기준 CER=0.0 | tests/test_accuracy_evaluator.py | T40 | [x] 완료 |
| TC-T104 | calc_cer_line_aligned - Pred 빈 문자열 → 전체 미매칭 CER=1.0 | tests/test_accuracy_evaluator.py | T40 | [x] 완료 |
| TC-T105 | calc_cer_line_aligned - GT 빈 문자열 → CER=0.0 | tests/test_accuracy_evaluator.py | T40 | [x] 완료 |
| TC-T106 | calc_cer_line_aligned - verbose=True → (float, list[tuple]) 반환 | tests/test_accuracy_evaluator.py | T40 | [x] 완료 |
| TC-T107 | calc_cer - 삽입 과다 시 CER>1.0 반환 (상한 제거) | tests/test_accuracy_evaluator.py | T40 | [x] 완료 |
| TC-T108 | group_ocr_to_lines - 같은 y대 bbox → 한 줄로 합침 | tests/test_accuracy_evaluator.py | T39 | [x] 완료 |
| TC-T109 | group_ocr_to_lines - y 차이 큰 bbox → 다른 줄로 분리 | tests/test_accuracy_evaluator.py | T39 | [x] 완료 |
| TC-T110 | group_ocr_to_lines - 같은 행 내 x좌표 순으로 정렬 | tests/test_accuracy_evaluator.py | T39 | [x] 완료 |
| TC-T111 | group_ocr_to_lines - 공백만 있는 bbox 제거 | tests/test_accuracy_evaluator.py | T39 | [x] 완료 |
| TC-T112 | group_ocr_to_lines - 빈 items → 빈 문자열 반환 | tests/test_accuracy_evaluator.py | T39 | [x] 완료 |

## 실행 결과

| 실행일 | ID | 결과 | 비고 |
|--------|-----|:----:|------|
| 2026-02-23 | TC-T03-1~4, TC-T05-1~4 | PASS (8/8) | 2.45s, Python 3.14.2, pytest 9.0.2 |
| 2026-02-23 | TC-T06~T12 (image_augmentor, preprocessor) | PASS (14/14) | 5.75s |
| 2026-02-23 | TC-T13~T19 (multi_ocr_runner) | PASS (11/11) | 0.64s |
| 2026-02-23 | TC-T22~T35 (input_validator, accuracy_evaluator, report_generator) | PASS (39/39) | 13.67s |
| 2026-02-24 | TC-T37-1~10 (td3009_page_selector) | PASS (10/10) | 6.71s, 전체 87 PASS 3 SKIPPED |
| 2026-03-03 | TC-T100~T112 (calc_cer_line_aligned, group_ocr_to_lines) | PASS (13/13) | 전체 107 PASS 3 SKIPPED |

**실패 시**: `d0004_todo.md`에 등록

---

# Part D: src 모듈 테스트

> **대상**: src/*.py 전체 모듈 | **실행**: `uv run pytest tests/ -v`

## 테스트 항목

| ID  | 모듈                                  | 테스트 파일                               | 상태                   |
| --- | ----------------------------------- | ------------------------------------- | -------------------- |
| D01 | src/td3001_pdf_splitter.py          | tests/test_pdf_splitter.py            | [x] 완료 (8/8 PASS)   |
| D02 | src/td3002_image_augmentor.py       | tests/test_image_augmentor.py         | [x] 완료 (9/9 PASS)   |
| D03 | src/td3003_preprocessor.py         | tests/test_preprocessor.py            | [x] 완료 (5/5 PASS)   |
| D04 | src/td3004_multi_ocr_runner.py      | tests/test_multi_ocr_runner.py        | [x] 완료 (11/11 PASS) |
| D05 | src/td3005_input_validator.py       | tests/test_input_validator.py         | [x] 완료 (8/8 PASS)   |
| D06 | src/td3006_accuracy_evaluator.py    | tests/test_accuracy_evaluator.py      | [x] 완료 (36/36 PASS) |
| D07 | src/td3007_report_generator.py      | tests/test_report_generator.py        | [x] 완료 (8/8 PASS)   |
| D08 | src/td3008_pipeline.py             | tests/test_pipeline.py                | [x] 완료 (3/3 PASS, 3 SKIPPED) |
| D09 | src/td3009_page_selector.py        | tests/test_td3009_page_selector.py    | [x] 완료 (10/10 PASS) |

## 실행 결과

| 실행일 | ID | 결과 | 비고 |
|--------|-----|:----:|------|
| 2026-02-23 | D01~D07 (전체 모듈 7개) | PASS (72/72) | 누적 |
| 2026-02-24 | D01~D09 (전체 모듈 9개) | PASS (87/87, 3 SKIPPED) | td-넘버링 적용 후 전체 |
| 2026-03-03 | D06 (calc_cer_line_aligned 13개 추가) | PASS (107/107, 3 SKIPPED) | S11 완료, TC-T100~T112 신규 |

**실패 시**: `d0004_todo.md`에 등록

---

## 관련 문서

- `doc/d0001_prd.md`: 요구사항 정의서
- `doc/d0002_plan.md`: 구현 계획
- `doc/d0004_todo.md`: TODO 및 디버깅
