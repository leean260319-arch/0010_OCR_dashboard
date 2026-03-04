# td2004_validation_reports.md - 데이터 전처리 결과: 검증 및 리포트

## 문서 정보
- **문서번호**: td2004
- **분류**: 데이터 전처리 결과 (td2000 시리즈)
- **작성일**: 2026-02-24
- **연결 소스**: td3006_accuracy_evaluator.py, td3007_report_generator.py
- **원본 데이터**: td2002_ocr_results.md

## 문서이력관리

| 버전 | 날짜 | 변경내용 |
|------|------|----------|
| v02 | 2026-02-24 | Tesseract 추가: 1.3절 신설, t-test 3쌍 추가, 리포트 파일 목록 갱신, 해석 3종으로 확장 |
| v01 | 2026-02-24 | 초기 생성 - T26/T30/T32~T35 완료 (검증 JSON 3종 + CSV 4종 + 차트 2종) |

---

## 1. 검증 결과 (T26: result_validation)

### 1.1 EasyOCR

| 버전 | 처리 파일 수 | 평균 CER |
|------|------------|---------|
| v1 (normal) | 8개 | 0.7366 |
| v2 (noise30+50, distort30+50) | 32개 | 0.8421 |
| v3 (noise70+90, distort70+90) | 32개 | 0.8570 |
| **전체** | **72개** | **0.8370** |

### 1.2 DocTR

| 버전 | 처리 파일 수 | 평균 CER |
|------|------------|---------|
| v1 (normal) | 8개 | 0.8657 |
| v2 (noise30+50, distort30+50) | 32개 | 0.8901 |
| v3 (noise70+90, distort70+90) | 32개 | 0.9112 |
| **전체** | **72개** | **0.8968** |

### 1.3 Tesseract

| 버전 | 처리 파일 수 | 평균 CER |
|------|------------|---------|
| v1 (normal) | 8개 | 0.8564 |
| v2 (noise30+50, distort30+50) | 32개 | 0.9269 |
| v3 (noise70+90, distort70+90) | 32개 | 0.9647 |
| **전체** | **72개** | **0.9359** |

> **비고**: CER이 높은 이유 - DocTR은 영어 위주 모델(한글 미지원), EasyOCR과 Tesseract는 한글 지원이나 복잡한 PDF 레이아웃에서 GT 텍스트 순서 불일치로 Levenshtein 거리가 크게 측정됨

---

## 2. 비교 검증 결과 (T30: comparative_validation)

| 검증 항목 | EasyOCR | DocTR | Tesseract |
|---------|---------|-------|-----------|
| 단조성 (v1<v2<v3) | **pass** | **pass** | **pass** |
| 임계 단계 (CER>50%) | stage1 | stage1 | stage1 |
| 급격한 성능 저하 | 없음 | 없음 | 없음 |

### t-test 결과 (v1 기준, 3쌍 비교)

| 비교 쌍 | p-value | 유의미 (p<0.05) | Cohen's d |
|---------|:-------:|:--------------:|:---------:|
| EasyOCR vs DocTR | 0.0538 | **False** | 0.8183 (대형) |
| EasyOCR vs Tesseract | 0.0408 | **True** | 0.8852 (대형) |
| DocTR vs Tesseract | 0.6442 | **False** | 0.1706 (소형) |

---

## 3. 생성된 리포트 파일

| Task | 파일명 | 내용 |
|------|--------|------|
| T23 | input_validation.json | 입력 검증 (8/8 valid) |
| T26 | result_validation_easy.json | EasyOCR 결과 검증 (72파일) |
| T26 | result_validation_doctr.json | DocTR 결과 검증 (72파일) |
| T36 | result_validation_tesseract.json | Tesseract 결과 검증 (72파일) |
| T30 | comparative_validation.json | 비교 검증 (단조성, 3쌍 t-test, 임계) |
| T32 | comparison_report.csv | 3종 라이브러리별 CER 비교 CSV |
| T32 | comparison_report.json | 3종 라이브러리별 CER 비교 JSON |
| T33 | v1.0_baseline.csv | v1.0 정상 이미지 결과 |
| T33 | v2.0_medium.csv | v2.0 중간 오염 결과 |
| T33 | v3.0_extreme.csv | v3.0 극심 오염 결과 |
| T34 | chart_cer_comparison.png | CER 비교 막대 차트 (3종) |
| T35 | chart_degradation_curve.png | 성능 저하 곡선 차트 (3종) |

---

## 4. 해석

### 4.1 CER 관찰
- **EasyOCR 최우수**: v1 CER 0.7366으로 3종 중 최저 오류율, 한글 지원 효과
- **DocTR vs Tesseract v1**: 두 라이브러리 유사 성능 (0.8657 vs 0.8564), t-test p=0.644 무차별
- **단조 증가 확인**: 3종 모두 v1→v2→v3 CER 단조 증가 (pass)
- **임계 단계 = stage1**: 정상 이미지에서도 CER > 50% - GT와 OCR 출력 간 순서 불일치로 인한 측정 오류 가능성

### 4.2 통계 분석
- **EasyOCR vs Tesseract** p=0.041: 통계적으로 유의미한 차이 (p<0.05), d=0.89 대형 효과
- **EasyOCR vs DocTR** p=0.054: 유의성 경계, d=0.82 대형 효과 (실질적 차이 존재)
- **DocTR vs Tesseract** p=0.644: 차이 없음 (v1 기준, 두 라이브러리 성능 동등)
- 표본 수 8개로 t-test 검정력 제한

### 4.3 조건별 특성
- **노이즈 내성**: EasyOCR > DocTR > Tesseract (noise90에서 Tesseract CER≈1.0)
- **왜곡 내성**: DocTR > EasyOCR ≈ Tesseract (distort30부터 EasyOCR/Tesseract 급격 저하)

---

## 관련 문서

- `td2002_ocr_results.md`: OCR 실행 결과
- `td2003_image_sets.md`: 이미지 세트 생성
- `td4001_ocr_performance_report.md`: 최종 성능 비교 보고서
- `td3006_accuracy_evaluator.md`: 정확도 평가 모듈
- `td3007_report_generator.md`: 리포트 생성 모듈
