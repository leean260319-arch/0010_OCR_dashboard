# td3010_page_classifier.md - 소스코드: PyMuPDF 기반 차트/표 페이지 감지

## 문서 이력 관리

| 버전 | 날짜 | 변경내용 |
|------|------|----------|
| v01 | 2026-02-27 | 초기 생성 (td3010 구현 완료, TC-P01~P07 7/7 PASS) |

---

## 문서 정보

- **문서번호**: td3010
- **분류**: 소스코드 (td3000 시리즈)
- **연결 소스**: src/td3010_page_classifier.py
- **작성일**: 2026-02-27

---

## 모듈 개요

PyMuPDF(`fitz`)를 사용해 PDF 페이지가 차트/표 페이지인지 자동 감지하는 모듈.

**의존성**: PyMuPDF (fitz)

---

## 감지 알고리즘

### 기준

| 기준 | 설명 | 임계값 |
|------|------|--------|
| thin_lines | 두께 < 8pt 인 벡터 선 수 (표 격자선) | >= 20 |
| image_count | 래스터 이미지 수 (차트 이미지) | >= 2 |

두 기준 중 **하나라도** 임계값 초과 시 차트/표 페이지로 분류.

### 실험 근거 (16페이지 기준)

| 페이지 | 유형 | thin_lines |
|--------|------|------------|
| p096 | 정상 (최대) | 9 |
| p119 | 차트/표 (최소) | 38 |

→ THIN_LINE_THRESHOLD = 20 → 오탐/미탐 0건

---

## 함수 목록

### detect_chart_page(pdf_path, page_num, thin_line_threshold=20, image_threshold=2) → dict

- PDF 1회 열기 → 단일 페이지 감지
- 반환:
  ```
  {
      is_chart_or_table: bool,
      thin_line_count:   int,   # 두께<8pt 벡터 선 수
      image_count:       int,   # 래스터 이미지 수
      drawing_count:     int,   # 전체 drawing 수
      reason:            str,   # 감지 근거 (예: "thin_lines=38>=20")
  }
  ```

### classify_pages(pdf_path, page_nums, thin_line_threshold=20, image_threshold=2) → dict[int, dict]

- PDF 1회 열기 → 여러 페이지 일괄 분류 (효율화)
- 반환: `{page_num: detect_chart_page 결과 dict}`

---

## 관련 테스트

`tests/test_page_classifier.py` - TC-P01~P07 (7/7 PASS)

| TC | 설명 | 결과 |
|----|------|------|
| TC-P01 | population p017 정상 페이지 → False | PASS |
| TC-P02 | population p119 수치표 → True | PASS |
| TC-P03 | population p120 수치표 → True | PASS |
| TC-P04 | tax_policy p116 통계표 → True | PASS |
| TC-P05 | tax_policy p008 텍스트 페이지 → False | PASS |
| TC-P06 | 반환 dict 필수 키 포함 확인 | PASS |
| TC-P07 | population p096 thin_lines=9 < 20 → False | PASS |
