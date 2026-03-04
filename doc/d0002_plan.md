# d0002_plan.md - OCR 라이브러리 성능 비교 테스트 구현 계획

## 문서 이력 관리

| 버전 | 날짜 | 변경 내용 | 작성자 |
|------|------|----------|--------|
| v3.1 | 2026-03-03 | S11 추가: calc_cer_line_aligned 파이프라인 적용 (T39/T40), td3011 단위개발문서 신설 | Claude |
| v3.0 | 2026-03-03 | S10 추가: 한국은행 PDF 2종(경제전망보고서 2025-02, 금융안정보고서 2024-12) 크롤링+OCR 파이프라인 스크립트 작성 | Claude |
| v2.9 | 2026-02-25 | S09 완료: PaddleOCR 실행(144 JSON), 4종 검증/리포트/차트 재생성 | Claude |
| v2.8 | 2026-02-24 | S08 완료: tax_policy_2025.pdf 전체 파이프라인(페이지선정→이미지세트→OCR 3종) 실행, td4001 v03 업데이트(5.4 PDF유형별비교 신설) | Claude |
| v2.7 | 2026-02-24 | S07 완료: Tesseract OCR 실행(72 JSON), result_validation_tesseract 생성, 3종 comparative_validation/comparison_report/차트 재생성, td4001 최종 보고서 생성 | Claude |
| v2.6 | 2026-02-24 | S06 완료: 이미지 세트 생성(88개), easyocr+doctr OCR 전체 실행(72×2 JSON), 검증+리포트 전 종목 생성 | Claude |
| v2.5 | 2026-02-24 | S05 완료: td3009_page_selector.py 구현 + 8페이지 선정/추출 완료 (TC-T37 10/10 PASS), src/doc 전체 td-넘버링 적용 | Claude |
| v2.4 | 2026-02-23 | S04 완료: input_validator, accuracy_evaluator, report_generator 구현 (T22~T35, 39/39 PASS) | Claude |
| v2.3 | 2026-02-23 | S03 완료: multi_ocr_runner.py 구현 (T13~T18 완료, 11/11 PASS) | Claude |
| v2.2 | 2026-02-23 | F01-00 초기 테스트 PDF 수동 선정 완료 반영, T00a/T00b 추가 (다운로드 완료) | Claude |
| v2.1 | 2026-02-23 | T02 PDF 선정 기준 추가 (전체 글자 수 15,000자 이상) | Claude |
| v2.0 | 2026-02-23 | PRD v1.6 기준 전면 재작성 (다중 라이브러리, PDF 파이프라인, 검증 프로세스 반영) | Claude |
| v1.0 | 2026-01-28 | 최초 작성 | Claude |

---

## 1. 구현 개요

### 1.1 프로젝트 요약

본 프로젝트는 한글 PDF 문서를 크롤링으로 수집하고 페이지별로 분할하여 이미지를 추출한 뒤, 정상 / 오염(노이즈 5단계) / 오염+변형(5단계) 세 가지 이미지 조건에서 PaddleOCR, EasyOCR, Tesseract OCR, DocTR 4종 OCR 라이브러리의 성능을 비교 측정하는 실험 프로젝트이다.

ground truth는 PDF 텍스트 레이어에서 직접 추출하여 수동 라벨링을 최소화하며, CER/WER 기반 정량 평가와 3단계 검증 프로세스(입력 검증 / 결과 검증 / 비교 검증)를 통해 결과의 신뢰성을 보장한다.

### 1.2 핵심 목표

1. 한글 PDF 문서 수집 및 페이지별 이미지/텍스트 자동 추출 파이프라인 구축
2. 정상 / 오염(5단계) / 오염+변형(5단계) 이미지 조건 세트 자동 생성
3. 4종 OCR 라이브러리 동일 조건 비교 실험 환경 구성
4. 모델 버전 단계별(v1.0 / v2.0 / v3.0) 성능 변화 측정
5. CER / WER 기반 정량 평가 자동화
6. 3레이어 검증 프로세스를 통한 실험 결과 신뢰성 확보
7. 라이브러리별 처리 속도 / 메모리 / 정확도 종합 비교 리포트 생성

### 1.3 기술 스택 요약

| 분류 | 라이브러리/도구 | 버전 | 용도 |
|------|--------------|------|------|
| 언어 | Python | 3.13+ | 메인 개발 언어 |
| 패키지 관리 | uv | latest | 의존성 관리 |
| PDF 처리 | pymupdf (fitz) | latest | 페이지 분할, 이미지 변환, 텍스트 추출 |
| OCR 라이브러리 1 | paddlepaddle + paddleocr | latest | PaddleOCR (한글 지원) |
| OCR 라이브러리 2 | easyocr | 1.7+ | EasyOCR CRAFT+CRNN (한글 지원) |
| OCR 라이브러리 3 | pytesseract | latest | Tesseract OCR 래퍼 (한글 지원) |
| OCR 라이브러리 4 | python-doctr | 0.8+ | DocTR 문서 특화 (영어 위주) |
| 이미지 처리 | opencv-python | 4.8+ | 전처리, 노이즈/왜곡 생성 |
| 이미지 처리 | pillow | 10.0+ | 이미지 로드/저장 |
| 배열 연산 | numpy | 1.24+ | 픽셀 연산 |
| 딥러닝 백엔드 | torch | 2.0+ | EasyOCR 백엔드 (CPU 모드) |
| 정확도 평가 | python-Levenshtein | latest | CER 계산 |
| 정확도 평가 | jiwer | latest | WER 계산 |
| 통계 검증 | scipy | latest | t-test, Wilcoxon signed-rank |
| 데이터 처리 | pandas | 2.0+ | 리포트 집계 |
| 시각화 | matplotlib | 3.7+ | 성능 비교 차트 |
| 테스트 | pytest | 7.0+ | 단위 테스트 |

### 1.4 실험 환경

| 항목 | 사양 |
|------|------|
| 장치 이름 | DESKTOP-77BDGG0 |
| 프로세서 | AMD Ryzen 5 5600G with Radeon Graphics (3.90 GHz) |
| RAM | 16.0 GB (15.3 GB 사용 가능) |
| 시스템 종류 | 64비트 운영 체제, x64 기반 프로세서 |
| GPU | Radeon Graphics 내장 (CUDA 미지원) |
| OS | Windows 11 |
| 실행 모드 | CPU 모드 고정 (EasyOCR gpu=False, PaddleOCR use_gpu=False) |
| 실행 명령 | uv run python |

---

## 2. WBS (Epic / Feature / Task)

### E01. 데이터 수집 및 준비

**목표**: 한글 PDF 수집 후 페이지별 이미지와 ground truth 텍스트 추출

#### F01-00: 초기 테스트 PDF 수동 선정 (완료)

> **목적**: 실험 파이프라인 검증을 위한 초기 테스트 데이터셋을 수동으로 선정하여 즉시 개발 착수. 추후 F01-01 크롤링으로 데이터셋 확장.

| Task | 설명 | 상태 | 산출물 |
|------|------|------|--------|
| T00a | 텍스트 위주 PDF 수동 선정 및 다운로드 (NABO - 사회적 포용성 제고를 위한 조세정책 개선과제) | **완료** | data/02_pdf_source/tax_policy_2025.pdf |
| T00b | 차트/이미지 혼합 PDF 수동 선정 및 다운로드 (NABO - NABO 인구전망 2025~2045) | **완료** | data/02_pdf_source/population_2025_2045.pdf |

**선정 PDF 상세**:

| 구분 | 파일명 | 크기 | PDF 버전 | 특징 | 출처 |
|------|--------|------|---------|------|------|
| PDF-A (텍스트 위주) | tax_policy_2025.pdf | 10.4 MB | PDF-1.4 | 정책분석 보고서, 텍스트 90%+, 차트 최소 | 국회예산정책처 |
| PDF-B (차트 혼합) | population_2025_2045.pdf | 9.2 MB | PDF-1.6 | 인구전망 보고서, 통계차트/그래프/시각화 다수 | 국회예산정책처 |

**PDF 유형별 테스트 목적**:
- PDF-A: 텍스트 위주 환경에서 4종 라이브러리 기준선 성능 측정
- PDF-B: 이미지/차트 영역이 포함된 실제 문서에서의 OCR 성능 측정 (텍스트 블록만 추출 정확도 평가)

---

#### F01-01: 한글 PDF 크롤링 수집 (추후 확장)

| Task | 설명 | 산출물 |
|------|------|--------|
| T01 | 크롤링 스크립트 작성 (requests, BeautifulSoup 기반, 한글 PDF URL 수집) | src/crawler.py |
| T02 | PDF 파일 유효성 검사 (텍스트 레이어 존재 여부, 스캔 PDF 제외, **전체 글자 수 15,000자 이상** 조건 충족 여부 확인) 및 data/02_pdf_source/ 저장 | 유효 PDF 파일 |

#### F01-02: PDF 페이지 분할 및 이미지/텍스트 추출

| Task | 설명 | 산출물 |
|------|------|--------|
| T03 | PyMuPDF(fitz) 기반 페이지 분할 모듈 작성 (split_pdf_to_images, extract_text_per_page 함수) | src/pdf_splitter.py |
| T04 | 페이지별 이미지 저장 (300 DPI, PNG, 파일명: {문서명}_p{N:03d}.png) | data/03_pdf_pages/ |
| T05 | 페이지별 ground truth 텍스트 추출 (PDF 텍스트 레이어 직접 추출, .txt 저장) | data/02_pdf_source/text/ |

---

### E02. 이미지 조건 세트 생성

**목표**: 정상 / 오염 5단계 / 오염+변형 5단계 이미지 파일 세트 생성 및 전처리 저장

#### F02-01: 정상 이미지 세트 구성

| Task | 설명 | 산출물 |
|------|------|--------|
| T06 | 원본 이미지를 data/04_normal/ 에 복사 (파일명: {원본파일명}_normal.png) | data/04_normal/ |

#### F02-02: 오염 이미지 세트 생성 (노이즈 5단계)

| Task | 설명 | 산출물 |
|------|------|--------|
| T07 | image_augmentor.py 오염 생성 함수 구현 (Gaussian 노이즈, Salt&Pepper, 얼룩 추가) | src/image_augmentor.py |
| T08 | 단계별(스케일 10/30/50/70/90) 오염 파일 생성 및 저장 (파일명: {원본파일명}_noise{스케일}.png) | data/05_noisy/ |

단계별 노이즈 파라미터 (공식: sigma=scale*0.6, sp_ratio=scale*0.0004, spot_radius=int(scale*0.4)):

| 단계 | 스케일 | Gaussian σ | S&P ratio | 얼룩 반경 | 설명 |
|------|--------|-----------|----------|---------|------|
| 1 | 10 | 6 | 0.004 | 4px | 미세 노이즈 (거의 정상) |
| 2 | 30 | 18 | 0.012 | 12px | 경미한 오염 |
| 3 | 50 | 30 | 0.02 | 20px | 중간 오염 |
| 4 | 70 | 42 | 0.028 | 28px | 심한 오염 |
| 5 | 90 | 54 | 0.036 | 36px | 극심한 오염 (판독 어려움) |

#### F02-03: 오염+변형 이미지 세트 생성 (5단계)

| Task | 설명 | 산출물 |
|------|------|--------|
| T09 | 왜곡 생성 함수 구현 (회전, 원근변환, 모션블러) | src/image_augmentor.py (add_distortion 함수) |
| T10 | 단계별 오염+변형 조합 파일 생성 (파일명: {원본파일명}_distort{스케일}.png) | data/06_noisy_distorted/ |

단계별 왜곡 파라미터 (공식: rotation=scale*0.2, offset=int(scale*0.6), kernel=int(scale*0.18)*2+1):

| 단계 | 스케일 | 회전 각도 | 원근 오프셋 | 모션블러 커널 | 설명 |
|------|--------|---------|-----------|------------|------|
| 1 | 10 | ±2° | 6px | 3px | 미세 기울기 |
| 2 | 30 | ±6° | 18px | 5px | 약한 변형 |
| 3 | 50 | ±10° | 30px | 9px | 중간 변형 |
| 4 | 70 | ±14° | 42px | 15px | 강한 변형 |
| 5 | 90 | ±18° | 54px | 21px | 극심한 변형 (레이아웃 붕괴) |

오염+변형 조합 스케일 매핑:

| 단계 | 노이즈 스케일 | 왜곡 스케일 |
|------|------------|-----------|
| 1 | 10 | 10 |
| 2 | 30 | 30 |
| 3 | 50 | 50 |
| 4 | 70 | 70 |
| 5 | 90 | 90 |

#### F02-04: 전처리 후 이미지 저장

| Task | 설명 | 산출물 |
|------|------|--------|
| T11 | preprocessor.py 전처리 파이프라인 구현 (그레이스케일 → 노이즈제거 → 이진화 → CLAHE → 리사이징) | src/preprocessor.py |
| T12 | 전처리 결과 이미지를 data/output/preprocessed/ 에 저장 (파일명: {원본파일명}_pre.png) | data/output/preprocessed/ |

전처리 단계:
- 그레이스케일 변환: cv2.cvtColor()
- 노이즈 제거: Gaussian Blur
- 이진화: Adaptive Threshold
- 대비 강화: CLAHE
- 리사이징: 장변 기준 1280px

---

### E03. 다중 라이브러리 OCR 실행

**목표**: 4종 라이브러리 순차 실행, 처리시간/메모리 측정, 버전별 결과 저장

#### F03-01: OCR 엔진 모듈화

| Task | 설명 | 산출물 |
|------|------|--------|
| T13 | PaddleOCR 래퍼 함수 구현 (use_gpu=False, lang='korean', 결과 공통 JSON 스키마 변환) | src/multi_ocr_runner.py 내 paddle_ocr() |
| T14 | EasyOCR 래퍼 함수 구현 (gpu=False, lang_list=['ko','en'], 결과 공통 JSON 스키마 변환) | src/multi_ocr_runner.py 내 easy_ocr() |
| T15 | Tesseract OCR 래퍼 함수 구현 (pytesseract, lang='kor+eng', 결과 공통 JSON 스키마 변환) | src/multi_ocr_runner.py 내 tesseract_ocr() |
| T16 | DocTR 래퍼 함수 구현 (CPU 모드, 결과 공통 JSON 스키마 변환) | src/multi_ocr_runner.py 내 doctr_ocr() |

OCR 결과 공통 JSON 스키마:
```json
{
  "text": "인식된 텍스트",
  "confidence": 0.92,
  "bbox": [[x1,y1],[x2,y2],[x3,y3],[x4,y4]],
  "processing_time_sec": 1.23,
  "peak_memory_mb": 512.5
}
```

OCR 라이브러리 실행 옵션:

| 라이브러리 | 한글 지원 | CPU 설정 키 옵션 |
|-----------|---------|----------------|
| PaddleOCR | 지원 (korean) | use_gpu=False, lang='korean', use_angle_cls=True |
| EasyOCR | 지원 (kor) | gpu=False, lang_list=['ko','en'] |
| Tesseract OCR | 지원 (kor) | lang='kor+eng', config='--psm 3' |
| DocTR | 제한적 (영어 위주) | CPU 기본, det_arch='db_resnet50' |

#### F03-02: 다중 라이브러리 일괄 실행

| Task | 설명 | 산출물 |
|------|------|--------|
| T17 | multi_ocr_runner.py 순차 실행 루프 구현 (time.perf_counter() + tracemalloc 동시 측정) | src/multi_ocr_runner.py |
| T18 | 라이브러리별 결과 JSON 저장 (data/output/ocr_results/{lib}/{파일명}.json) | 4개 라이브러리 결과 JSON |

저장 경로:
- PaddleOCR: data/output/ocr_results/paddle/{파일명}.json
- EasyOCR: data/output/ocr_results/easy/{파일명}.json
- Tesseract: data/output/ocr_results/tesseract/{파일명}.json
- DocTR: data/output/ocr_results/doctr/{파일명}.json

성능 측정 방법:
```python
import time, tracemalloc
tracemalloc.start()
start_time = time.perf_counter()
result = ocr_function(image)
elapsed = time.perf_counter() - start_time
current, peak = tracemalloc.get_traced_memory()
tracemalloc.stop()
# peak_memory_mb = peak / 1024 / 1024
```

#### F03-03: 모델 버전별 실행

| Task | 설명 | 산출물 |
|------|------|--------|
| T19 | v1.0 실행 (data/04_normal/ 정상 이미지 대상, 4종 라이브러리) | v1.0 결과 JSON, v1.0_baseline.csv |
| T20 | v2.0 실행 (noise30/50, distort30/50 이미지 대상, 4종 라이브러리) | v2.0 결과 JSON, v2.0_medium.csv |
| T21 | v3.0 실행 (noise70/90, distort70/90 이미지 대상, 4종 라이브러리) | v3.0 결과 JSON, v3.0_extreme.csv |

버전별 데이터셋 매핑:

| 버전 | 조건 | 사용 스케일 | 데이터 경로 |
|------|------|-----------|-----------|
| v1.0 | 정상 | - | data/04_normal/ |
| v2.0 | 오염 2~3단계 | 30, 50 | data/05_noisy/..._noise30, _noise50 |
| v2.0 | 오염+변형 2~3단계 | 30, 50 | data/06_noisy_distorted/..._distort30, _distort50 |
| v3.0 | 오염 4~5단계 | 70, 90 | data/05_noisy/..._noise70, _noise90 |
| v3.0 | 오염+변형 4~5단계 | 70, 90 | data/06_noisy_distorted/..._distort70, _distort90 |

---

### E04. 검증 프로세스

**목표**: 3레이어 검증(입력/결과/비교)으로 실험 신뢰성 보장

#### F04-01: 레이어1 입력 검증 (Input Validation)

**실행 시점**: 파이프라인 1단계(PDF 분할) 완료 직후

| Task | 설명 | 산출물 |
|------|------|--------|
| T22 | input_validator.py 구현 (파일 존재, 해상도 기준, ground truth 최소 글자 수 50자, 파일 손상 여부) | src/input_validator.py |
| T23 | 검증 결과 input_validation.json 출력 (total_pages, valid_pages, excluded_pages 목록 포함) | data/output/reports/input_validation.json |

입력 검증 항목:

| 항목 | 검증 기준 | 실패 시 처리 |
|------|---------|------------|
| PDF ground truth 추출 완료 | 페이지별 .txt 파일 존재 여부 | 해당 페이지 제외 + 경고 로그 |
| 이미지 파일 생성 완료 | 단계별 예상 파일 수 vs 실제 수 비교 | 누락 파일 재생성 |
| 이미지 해상도 기준 | DPI 300, 최소 640x480 충족 | 해당 이미지 제외 |
| 파일 손상 여부 | PIL로 이미지 열기 시도 | 손상 파일 목록 기록 후 제외 |
| ground truth 최소 글자 수 | 페이지당 50자 이상 | 짧은 페이지 제외 |

출력 JSON 구조:
```json
{
  "total_pages": 100,
  "valid_pages": 97,
  "excluded_pages": [{"page": 3, "reason": "text_too_short"}],
  "validation_passed": true
}
```

#### F04-02: 레이어2 결과 검증 (Result Validation)

**실행 시점**: 각 라이브러리 OCR 실행 직후

| Task | 설명 | 산출물 |
|------|------|--------|
| T24 | CER/WER 계산 모듈 구현 (python-Levenshtein으로 CER, jiwer로 WER, 정규화 CER) | src/accuracy_evaluator.py 내 calc_cer(), calc_wer() |
| T25 | 신뢰도 이상치 탐지 구현 (confidence=0 과다 30% 이상, 전체 빈 결과, 평균 confidence<0.2) | src/accuracy_evaluator.py 내 detect_anomaly() |
| T26 | 라이브러리별 result_validation_{lib}.json 출력 | data/output/reports/result_validation_{lib}.json |

결과 검증 항목:

| 이상 유형 | 탐지 조건 | 조치 |
|---------|---------|------|
| 신뢰도 제로 과다 | 결과의 30% 이상이 confidence=0 | 해당 페이지 재처리 플래그 |
| 전체 빈 결과 | OCR 결과 텍스트 없음 | 오류 로그 + 제외 |
| 극단적 저신뢰도 | 평균 신뢰도 < 0.2 | 경고 로그 |

결과 필터링: 신뢰도 0.3 미만 결과 제거, IoU 기반 중복 바운딩박스 제거

#### F04-03: 레이어3 비교 검증 (Comparative Validation)

**실행 시점**: 파이프라인 6단계(리포트 생성) 완료 후 전체 결과 집계 시

| Task | 설명 | 산출물 |
|------|------|--------|
| T27 | 단조성 확인 구현 (v1.0 CER < v2.0 CER < v3.0 CER, 노이즈 단계 간 단조 증가 검증) | src/accuracy_evaluator.py 내 monotonicity_check() |
| T28 | t-test 유의미성 검증 구현 (scipy.stats.ttest_rel, Wilcoxon signed-rank, Cohen's d) | src/accuracy_evaluator.py 내 ttest_libs() |
| T29 | 임계 단계 탐지 구현 (CER 50% 초과 첫 단계, 이전 단계 대비 CER 20%p 급증 단계) | src/accuracy_evaluator.py 내 detect_threshold_stage() |
| T30 | comparative_validation.json 출력 (단조성/유의미성/임계단계 종합) | data/output/reports/comparative_validation.json |

비교 검증 기준:

| 검증 유형 | 기준 | 위반 시 처리 |
|---------|------|------------|
| 버전 간 단조 증가 | CER(v1.0) < CER(v2.0) < CER(v3.0) | 경고 로그 + 재검토 플래그 |
| 노이즈 단계 간 단조 증가 | 단계1 < 2 < 3 < 4 < 5 | 해당 단계 데이터 재생성 검토 |
| 통계적 유의미성 | p-value < 0.05 | 결과에 비유의미 표기 |
| 효과 크기 | Cohen's d > 0.5 (중간 이상) | 결과에 효과크기 표기 |
| 판독 불가 임계 | CER 50% 초과 | 임계 단계로 기록 |
| 급격한 성능 저하 | 이전 단계 대비 CER 20%p 급증 | 급격한 성능 저하 단계로 기록 |

출력 JSON 구조:
```json
{
  "monotonicity": {"paddle": "pass", "easy": "pass", "tesseract": "warn", "doctr": "pass"},
  "significance": {
    "paddle_vs_easy": {"p_value": 0.003, "significant": true, "cohens_d": 0.72}
  },
  "threshold_detection": {
    "paddle": {"noise_threshold_stage": 4, "distort_threshold_stage": 3},
    "easy":   {"noise_threshold_stage": 4, "distort_threshold_stage": 3},
    "tesseract": {"noise_threshold_stage": 3, "distort_threshold_stage": 2},
    "doctr":  {"noise_threshold_stage": 3, "distort_threshold_stage": 2}
  }
}
```

---

### E05. 리포트 생성 및 시각화

**목표**: 라이브러리 x 조건 x 단계 교차 분석 리포트 및 시각화 차트 생성

#### F05-01: 비교 리포트 생성

| Task | 설명 | 산출물 |
|------|------|--------|
| T31 | accuracy_evaluator.py 교차 분석 구현 (라이브러리 x 이미지 조건 x 단계별 정확도 집계) | src/accuracy_evaluator.py |
| T32 | comparison_report.csv (수치: 정확도/처리시간/메모리) + comparison_report.json (상세: 바운딩박스/텍스트) | data/output/reports/ |

#### F05-02: 버전별 리포트

| Task | 설명 | 산출물 |
|------|------|--------|
| T33 | v1.0_baseline.csv / v2.0_medium.csv / v3.0_extreme.csv 저장 | data/output/reports/ |

#### F05-03: 시각화

| Task | 설명 | 산출물 |
|------|------|--------|
| T34 | 라이브러리별 CER 비교 막대 차트 생성 (matplotlib, 조건별) | data/output/reports/chart_cer_comparison.png |
| T35 | 단계별 성능 저하 곡선 차트 생성 (x: 노이즈/왜곡 단계, y: CER, 라이브러리별 선) | data/output/reports/chart_degradation_curve.png |

---

## 3. 스프린트 계획

| 스프린트 | 기간 | Epic | 주요 산출물 |
|---------|------|------|-----------|
| S00 | 사전 | E01-F01-00 | **[완료]** 초기 테스트 PDF 2종 수동 선정 및 다운로드 (tax_policy_2025.pdf, population_2025_2045.pdf) |
| S01 | 1주차 | E01-F01-02 | **[완료]** td3001_pdf_splitter.py, data/03_pdf_pages/ 이미지, data/02_pdf_source/text/ ground truth |
| S02 | 2주차 | E02 | **[완료]** td3002_image_augmentor.py, td3003_preprocessor.py, data/04_normal/ / data/05_noisy/ / data/06_noisy_distorted/ 완성 |
| S03 | 3주차 | E03 | **[완료]** td3004_multi_ocr_runner.py, 4종 OCR 래퍼+성능측정 (TC-T13~T19, 11/11 PASS) |
| S04 | 4주차 | E04 + E05 | **[완료]** td3005~td3007 구현, td3008_pipeline.py, 검증 3레이어 모듈, 리포트/시각화 모듈 (TC-T22~T35, 39/39 PASS) |
| S05 | 5주차 | E01-데이터선정 | **[완료]** td3009_page_selector.py 구현 + population_2025_2045.pdf 8페이지 선정/추출 (TC-T37, 10/10 PASS) |
| S06 | 6주차 | E03+E04+E05 | **[완료]** 이미지 세트 생성(88개), easyocr+doctr OCR 실행(v1~v3), T23/T26/T30/T32~T35 전 종목 완료 |
| S07 | 7주차 | E03+E04+E05 | **[완료]** Tesseract OCR 실행(72 JSON), 3종 검증/리포트/차트 재생성, td4001 최종 보고서 |
| S08 | 8주차 | E01+E03+E04 | **[완료]** tax_policy_2025.pdf 파이프라인(페이지선정+이미지세트+OCR 3종), 2 PDF 합산 검증/리포트 갱신 |
| S09 | 9주차 | E03+E04+E05 | **[완료]** PaddleOCR 실행 및 4종 검증: Python 3.13 venv 구성, AMD CPU 패치, 144 JSON 생성, result_validation_paddle.json, comparative_validation.json/차트 4종 재생성 |
| S10 | 10주차 | E01 | **[완료]** 한국은행 PDF 2종(bok_economic_outlook_2025_02, bok_financial_stability_2024_12) 크롤링+OCR 파이프라인 스크립트 작성 |
| S11 | 11주차 | E04+E05 | **[완료]** calc_cer_line_aligned 파이프라인 적용 (T39/T40), LIBS 4종 확장, td3011 단위개발문서 신설 |

---

## 4. 기술 설계

### 4.1 src/ 모듈 설계

| 파일 | 역할 | 주요 함수 |
|------|------|---------|
| td3001_pdf_splitter.py | PDF 분할 및 텍스트 추출 | split_pdf_to_images(pdf_path, dpi=300), extract_text_per_page(pdf_path) |
| td3002_image_augmentor.py | 이미지 조건 세트 생성 | add_noise(img, scale), add_distortion(img, scale), generate_noisy_set(), generate_distorted_set() |
| td3003_preprocessor.py | OCR용 이미지 전처리 | preprocess(img), save_preprocessed(img, output_path) |
| td3004_multi_ocr_runner.py | 4종 OCR 일괄 실행 | run_all_libs(img_path), paddle_ocr(img), easy_ocr(img), tesseract_ocr(img), doctr_ocr(img), measure_performance(func) |
| td3005_input_validator.py | 레이어1 입력 검증 | validate_inputs(pages_dir, gt_dir), save_report(result, output_path) |
| td3006_accuracy_evaluator.py | CER/WER 계산 및 비교 검증 | calc_cer(gt, pred), calc_wer(gt, pred), detect_anomaly(results), monotonicity_check(v1, v2, v3), ttest_libs(cer_a, cer_b), detect_threshold_stage(cer_by_stage) |
| td3007_report_generator.py | 리포트 생성 및 시각화 | generate_comparison_report(cer_data, perf_data, output_dir), generate_version_reports(), plot_cer_comparison(data), plot_degradation_curve(data) |
| td3008_pipeline.py | 파이프라인 오케스트레이션 | run_data_prep(), run_ocr(), run_validation(), run_reports(), run_full_pipeline() |
| td3009_page_selector.py | PDF 페이지 선정 및 추출 | analyze_pdf_pages(pdf_path), select_pages(pdf_path, n_text=6, n_image=2, min_chars=800), extract_selected_pages(pdf_path, selected, output_dir), save_selection_report() |

### 4.2 데이터 흐름

```
PDF (data/02_pdf_source/)
    |
    v
pdf_splitter.py
    |-- pages(PNG) → data/03_pdf_pages/
    `-- gt(TXT)    → data/02_pdf_source/text/
    |
    v
[레이어1 입력 검증] input_validator.py
    → data/output/reports/input_validation.json
    |
    v
image_augmentor.py
    |-- normal    → data/04_normal/
    |-- noisy_N   → data/05_noisy/
    `-- distort_N → data/06_noisy_distorted/
    |
    v
preprocessor.py → data/output/preprocessed/
    |
    v
multi_ocr_runner.py
    |-- paddle    → data/output/ocr_results/paddle/
    |-- easy      → data/output/ocr_results/easy/
    |-- tesseract → data/output/ocr_results/tesseract/
    `-- doctr     → data/output/ocr_results/doctr/
    |
    v
[레이어2 결과 검증] accuracy_evaluator.py
    → data/output/reports/result_validation_{lib}.json
    |
    v
report_generator.py
    |-- comparison_report.csv / .json
    |-- v1.0_baseline.csv / v2.0_medium.csv / v3.0_extreme.csv
    |-- chart_cer_comparison.png
    `-- chart_degradation_curve.png
    |
    v
[레이어3 비교 검증] accuracy_evaluator.py
    → data/output/reports/comparative_validation.json
```

### 4.3 파라미터 상수 정의

노이즈/왜곡 단계별 파라미터를 config.json 또는 constants.py에 정의:

| 스케일 | Gaussian σ | S&P ratio | 얼룩 반경 | 회전각 | 원근 오프셋 | 모션블러 커널 |
|--------|-----------|----------|---------|------|-----------|------------|
| 10 | 6 | 0.004 | 4px | ±2° | 6px | 3px |
| 30 | 18 | 0.012 | 12px | ±6° | 18px | 5px |
| 50 | 30 | 0.02 | 20px | ±10° | 30px | 9px |
| 70 | 42 | 0.028 | 28px | ±14° | 42px | 15px |
| 90 | 54 | 0.036 | 36px | ±18° | 54px | 21px |

### 4.4 파일명 규칙

| 종류 | 파일명 형식 | 예시 |
|------|-----------|------|
| PDF 원본 | {문서명}.pdf | report_2025.pdf |
| 페이지 이미지 | {문서명}_p{N:03d}.png | report_2025_p001.png |
| ground truth | {문서명}_p{N:03d}.txt | report_2025_p001.txt |
| 정상 이미지 | {문서명}_p{N:03d}_normal.png | report_2025_p001_normal.png |
| 오염 이미지 | {문서명}_p{N:03d}_noise{스케일}.png | report_2025_p001_noise50.png |
| 오염+변형 | {문서명}_p{N:03d}_distort{스케일}.png | report_2025_p001_distort50.png |
| 전처리 이미지 | {원본파일명}_pre.png | report_2025_p001_normal_pre.png |
| OCR 결과 | {원본파일명}.json | report_2025_p001_noise50.json |

### 4.5 검증 실행 흐름

```
[파이프라인 1단계 완료]
   |
   v
레이어 1: 입력 검증
   - 통과 → 다음 단계 진행
   - 실패 → 문제 파일 제외 후 진행 (중단 없음)
   |
   v
[파이프라인 4단계: OCR 실행]
   |
   v
레이어 2: 결과 검증 (라이브러리별 즉시 실행)
   - CER/WER 계산
   - 이상치 탐지
   - JSON 스키마 검증
   |
   v
[파이프라인 6단계: 리포트 생성]
   |
   v
레이어 3: 비교 검증 (전체 결과 집계 후 실행)
   - 단조성 확인
   - t-test 유의미성 검증
   - 임계 단계 탐지
   |
   v
[최종 검증 리포트 생성]
   - data/output/reports/input_validation.json
   - data/output/reports/result_validation_{lib}.json
   - data/output/reports/comparative_validation.json
```

---

## 5. 리스크 관리

| 리스크 | 확률 | 영향 | 대응 방안 |
|--------|------|------|---------|
| CPU 모드 처리 속도 과다 | 높음 | 높음 | 페이지 수 제한 (테스트용 10~20페이지), 라이브러리 순차 실행으로 메모리 관리 |
| PaddleOCR / DocTR 한글 인식 저조 | 중간 | 중간 | 기대치 낮게 설정, 결과 그대로 기록 (비교 목적) |
| PDF ground truth 추출 불량 (스캔 PDF) | 중간 | 높음 | 텍스트 레이어 있는 PDF만 선정, 스캔 PDF 크롤링 단계에서 제외 |
| 메모리 부족 (16GB RAM) | 낮음 | 높음 | 라이브러리 순차 실행, 각 실행 후 모델 객체 명시적 해제 (del, gc.collect()) |
| DocTR 한글 지원 부재 | 높음 | 낮음 | 영문 혼합 문서에서의 비교 데이터로 활용, 결과 그대로 리포트 |
| 노이즈/왜곡 파라미터 단조성 미보장 | 낮음 | 중간 | 생성 후 레이어3 단조성 검증에서 자동 탐지 |
| ground truth 공백/특수문자 처리 불일치 | 중간 | 중간 | CER 계산 시 정규화 (대소문자, 공백 통일) 전처리 적용 |

---

## 6. 의사결정 기록

| 날짜 | 결정 사항 | 이유 |
|------|---------|------|
| 2026-02-23 | CPU 모드 고정 | Ryzen 5 5600G 내장 GPU는 CUDA 미지원으로 GPU 가속 불가 |
| 2026-02-23 | 노이즈/왜곡 5단계 (스케일 10/30/50/70/90) | 균등 간격으로 성능 저하 곡선 관찰 가능, 실험 시간 과다 방지 |
| 2026-02-23 | ground truth = PDF 텍스트 레이어 직접 추출 | 수동 라벨링 없이 자동화 가능, 스캔 PDF 제외로 품질 보장 |
| 2026-02-23 | DocTR 포함 (한글 지원 제한적) | 영문 혼합 문서 처리 비교 목적, 4종 라이브러리 종합 비교를 위해 포함 |
| 2026-02-23 | v1.0 / v2.0 / v3.0 3단계 버전 구조 | 단조적 난이도 증가로 성능 저하 패턴을 단계적으로 관찰 가능 |
| 2026-02-23 | 검증 3레이어 구조 (입력/결과/비교) | 각 파이프라인 단계에서 독립적 품질 보장, 문제 조기 발견 |
| 2026-02-23 | 전처리 결과 이미지 파일 저장 | OCR 입력 이미지 재현성 보장, 디버깅 및 결과 검토 용이 |
| 2026-02-23 | 신뢰도 필터링 임계값 0.3 | 너무 낮은 신뢰도 결과 제거로 평가 왜곡 방지 |

---

## 7. 진행 추적

| Task | 담당 | 상태 | 완료일 | 비고 |
|------|------|------|------|------|
| T00a (텍스트 위주 PDF 수동 선정) | Claude | **완료** | 2026-02-23 | tax_policy_2025.pdf (10.4MB, PDF-1.4) |
| T00b (차트혼합 PDF 수동 선정) | Claude | **완료** | 2026-02-23 | population_2025_2045.pdf (9.2MB, PDF-1.6) |
| T01 (crawler.py) | - | 대기 | - | 한글 PDF 크롤링 (추후 확장) |
| T02 (PDF 유효성 검사) | - | 대기 | - | 텍스트 레이어 유무 확인 |
| T03 (pdf_splitter.py) | Claude | **완료** | 2026-02-23 | split_pdf_to_images, extract_text_per_page |
| T04 (페이지 이미지 저장) | Claude | **완료** | 2026-02-23 | 300 DPI PNG (split_pdf_to_images 내 포함) |
| T05 (ground truth 추출) | Claude | **완료** | 2026-02-23 | .txt 저장 (extract_text_per_page 내 포함) |
| T06 (정상 이미지 복사) | Claude | **완료** | 2026-02-23 | save_normal() - image_augmentor.py 내 포함 |
| T07 (image_augmentor.py 오염) | Claude | **완료** | 2026-02-23 | add_noise() - Gaussian, S&P, 얼룩 |
| T08 (오염 이미지 5단계) | Claude | **완료** | 2026-02-23 | generate_noisy_set() - 스케일 10/30/50/70/90 |
| T09 (image_augmentor.py 왜곡) | Claude | **완료** | 2026-02-23 | add_distortion() - 회전, 원근, 모션블러 |
| T10 (오염+변형 이미지 5단계) | Claude | **완료** | 2026-02-23 | generate_distorted_set() - 스케일 10/30/50/70/90 |
| T11 (preprocessor.py) | Claude | **완료** | 2026-02-23 | preprocess() - 5단계 파이프라인 |
| T12 (전처리 이미지 저장) | Claude | **완료** | 2026-02-23 | save_preprocessed() - {stem}_pre.png |
| T13 (PaddleOCR 래퍼) | Claude | **완료** | 2026-02-23 | paddle_ocr() - use_gpu=False |
| T14 (EasyOCR 래퍼) | Claude | **완료** | 2026-02-23 | easy_ocr() - gpu=False |
| T15 (Tesseract 래퍼) | Claude | **완료** | 2026-02-23 | tesseract_ocr() - pytesseract |
| T16 (DocTR 래퍼) | Claude | **완료** | 2026-02-23 | doctr_ocr() - CPU 모드 |
| T17 (multi_ocr_runner.py) | Claude | **완료** | 2026-02-23 | measure_performance() - time+tracemalloc |
| T18 (결과 JSON 저장) | Claude | **완료** | 2026-02-23 | save_ocr_result() - {lib}/{img_stem}.json |
| T19 (v1.0 실행) | Claude | **완료** | 2026-02-24 | easy+doctr+tesseract × 8페이지 v1_normal |
| T20 (v2.0 실행) | Claude | **완료** | 2026-02-24 | easy+doctr+tesseract × 32파일 noise30/50+distort30/50 |
| T21 (v3.0 실행) | Claude | **완료** | 2026-02-24 | easy+doctr+tesseract × 32파일 noise70/90+distort70/90 |
| T22 (input_validator.py) | Claude | **완료** | 2026-02-23 | validate_inputs(), save_report() |
| T23 (input_validation.json) | Claude | **완료** | 2026-02-24 | 8/8 valid |
| T24 (CER/WER 계산 모듈) | Claude | **완료** | 2026-02-23 | calc_cer(), calc_wer() - Levenshtein 내장 구현 |
| T25 (신뢰도 이상치 탐지) | Claude | **완료** | 2026-02-23 | detect_anomaly() - confidence 기반 |
| T26 (result_validation JSON) | Claude | **완료** | 2026-02-24 | result_validation_{easy,doctr,tesseract}.json |
| T27 (단조성 확인) | Claude | **완료** | 2026-02-23 | monotonicity_check() - v1<v2<v3 |
| T28 (t-test 검증) | Claude | **완료** | 2026-02-23 | ttest_libs() - scipy.stats.ttest_rel + Cohen's d |
| T29 (임계 단계 탐지) | Claude | **완료** | 2026-02-23 | detect_threshold_stage() - CER>50% / 20%p 급증 |
| T30 (comparative_validation.json) | Claude | **완료** | 2026-02-24 | 3종 단조성/t-test/임계탐지 포함 |
| T36 (Tesseract OCR 실행) | Claude | **완료** | 2026-02-24 | Tesseract v5.4 kor+eng, 72 JSON 생성 |
| T37 (PaddleOCR 실행 완료) | Claude | **완료** | 2026-02-25 | Python 3.13 venv (.venv_paddle), 144 JSON 생성 |
| T38 (4종 검증 재실행) | Claude | **완료** | 2026-02-25 | result_validation_paddle.json (avg_CER=0.7659), comparative_validation.json 4종 갱신 |
| T31 (교차 분석) | Claude | **완료** | 2026-02-23 | generate_comparison_report() - 라이브러리 x 조건 |
| T32 (comparison_report) | Claude | **완료** | 2026-02-23 | CSV + JSON - report_generator.py |
| T33 (버전별 리포트) | Claude | **완료** | 2026-02-23 | generate_version_reports() - v1/v2/v3 CSV |
| T34 (CER 비교 차트) | Claude | **완료** | 2026-02-23 | plot_cer_comparison() - matplotlib Agg |
| T35 (성능 저하 곡선 차트) | Claude | **완료** | 2026-02-23 | plot_degradation_curve() - 단계별 선 그래프 |
| T39 (load_ocr_text y정렬) | Claude | **완료** | 2026-03-03 | run_validation_reports.py: bbox y좌표 정렬 + 개행 연결 방식으로 변경 |
| T40 (calc_cer_line_aligned 적용) | Claude | **완료** | 2026-03-03 | run_validation_reports.py: calc_cer → calc_cer_line_aligned 교체, LIBS 4종 확장 |

---

## 문서 종료

본 계획서는 PRD v1.6을 기준으로 작성되었으며, PRD 요구사항 변경 시 함께 업데이트한다.
구현 진행 중 발견되는 이슈는 doc/d0004_todo.md 디버깅 섹션에 기록한다.
