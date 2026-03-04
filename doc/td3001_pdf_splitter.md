# td3001_pdf_splitter.md - 소스코드: PDF 분할 및 GT 추출

## 문서 정보
- **문서번호**: td3001
- **분류**: 소스코드 (td3000 시리즈)
- **연결 소스**: src/td3001_pdf_splitter.py
- **작성일**: 2026-02-24

## 문서이력관리

| 버전 | 날짜 | 변경내용 |
|------|------|----------|
| v01 | 2026-02-24 | 초기 생성 |

---

## 모듈 개요

PDF 파일을 페이지별 PNG 이미지로 분할하고, 텍스트 레이어에서 ground truth를 추출하는 모듈.

**의존성**: pymupdf (fitz)

---

## 함수 목록

### split_pdf_to_images(pdf_path, output_dir, dpi=300, max_pages=None)
- **설명**: PDF를 페이지별 PNG 이미지로 분할
- **입력**: pdf_path(Path), output_dir(Path), dpi(int), max_pages(int|None)
- **출력**: list[Path] - 생성된 PNG 파일 경로 목록
- **파일명 규칙**: `{pdf_stem}_p{N:03d}.png`

### extract_text_per_page(pdf_path, output_dir, min_chars=50, max_pages=None)
- **설명**: 텍스트 레이어에서 페이지별 ground truth 추출
- **입력**: pdf_path(Path), output_dir(Path), min_chars(int)
- **출력**: dict[int, str] - {page_index: text}
- **필터**: min_chars 미만 페이지 제외
- **파일명 규칙**: `{pdf_stem}_p{N:03d}.txt`

---

## 관련 테스트

`tests/test_pdf_splitter.py` - TC-T03, TC-T05 (8/8 PASS)
