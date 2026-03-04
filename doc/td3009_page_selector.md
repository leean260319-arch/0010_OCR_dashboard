# td3009_page_selector.md - 소스코드: PDF 페이지 선정 및 추출

## 문서 정보
- **문서번호**: td3009
- **분류**: 소스코드 (td3000 시리즈)
- **연결 소스**: src/td3009_page_selector.py
- **작성일**: 2026-02-24
- **연결 데이터**: td1001_selected_pages.md, td2001_extraction_results.md

## 문서이력관리

| 버전 | 날짜 | 변경내용 |
|------|------|----------|
| v01 | 2026-02-24 | 초기 생성 - 8페이지 선정 로직 구현 |

---

## 모듈 개요

PDF에서 조건에 맞는 페이지를 선정하고 텍스트+이미지로 추출하는 모듈.

**의존성**: pymupdf (fitz)

**선정 기준**:
- 텍스트 페이지: `get_text()` 길이 ≥ min_chars (기본 800자), 이미지 없는 페이지 우선
- 이미지 페이지: `get_images()` 비어있지 않음, 글자 수 ≥ 50자

---

## 함수 목록

### analyze_pdf_pages(pdf_path) → list[dict]
- 전체 페이지 분석
- 출력: `[{page_num, char_count, has_images}]`

### select_pages(pdf_path, n_text=6, n_image=2, min_chars=800) → list[dict]
- 조건 기반 페이지 선정
- 출력: `[{page_num, char_count, has_images, page_type}]` (page_num 오름차순)

### extract_selected_pages(pdf_path, selected, output_dir, dpi=300) → list[dict]
- 선정 페이지를 `.txt` + `.png`로 추출
- 파일명: `{pdf_stem}_p{N:03d}.txt / .png`
- 출력: `[{page_num, page_type, char_count, text_path, image_path}]`

### save_selection_report(selected, extraction, output_path) → Path
- 선정+추출 결과를 JSON으로 저장

---

## 실행 결과 (population_2025_2045.pdf)

| 페이지 | 분류 | 글자 수 |
|--------|------|---------|
| p017~p023, p096 | 텍스트 | 1,271~2,464자 |
| p119, p120 | 이미지 | 1,652~1,671자 |

---

## 관련 테스트

`tests/test_td3009_page_selector.py` - TC-T37 (10/10 PASS)
