# td2001_extraction_results.md - 데이터 전처리 결과: 페이지 추출

## 문서 정보
- **문서번호**: td2001
- **분류**: 데이터 전처리 결과 (td2000 시리즈)
- **작성일**: 2026-02-24
- **연결 소스**: td3009_page_selector.py
- **원본 데이터**: td1001_selected_pages.md

## 문서이력관리

| 버전 | 날짜 | 변경내용 |
|------|------|----------|
| v01 | 2026-02-24 | 초기 생성 - 8페이지 텍스트+이미지 추출 완료 |

---

## 1. 추출 설정

| 항목 | 값 |
|------|-----|
| 대상 PDF | population_2025_2045.pdf |
| 선정 페이지 수 | 8페이지 |
| 이미지 DPI | 300 DPI |
| 텍스트 인코딩 | UTF-8 |
| 출력 경로 | data/output/selected_pages/ |

---

## 2. 추출 결과

| 페이지 | 분류 | 텍스트 파일 | 크기 | 이미지 파일 | 크기 |
|--------|------|-----------|------|-----------|------|
| p017 | 텍스트 | population_2025_2045_p017.txt | 4,238 B | population_2025_2045_p017.png | 170 KB |
| p018 | 텍스트 | population_2025_2045_p018.txt | 2,533 B | population_2025_2045_p018.png | 148 KB |
| p021 | 텍스트 | population_2025_2045_p021.txt | 4,256 B | population_2025_2045_p021.png | 230 KB |
| p022 | 텍스트 | population_2025_2045_p022.txt | 4,949 B | population_2025_2045_p022.png | 269 KB |
| p023 | 텍스트 | population_2025_2045_p023.txt | 3,633 B | population_2025_2045_p023.png | 226 KB |
| p096 | 텍스트 | population_2025_2045_p096.txt | 3,058 B | population_2025_2045_p096.png | 760 KB |
| p119 | **이미지** | population_2025_2045_p119.txt | 2,095 B | population_2025_2045_p119.png | 434 KB |
| p120 | **이미지** | population_2025_2045_p120.txt | 2,170 B | population_2025_2045_p120.png | 412 KB |

---

## 3. 파일 구조

```
data/
└── output/
    ├── selected_pages/
    │   ├── population_2025_2045_p017.txt
    │   ├── population_2025_2045_p017.png
    │   ├── population_2025_2045_p018.txt
    │   ├── population_2025_2045_p018.png
    │   ├── population_2025_2045_p021.txt  ← 이하 동일 패턴
    │   ├── population_2025_2045_p021.png
    │   ├── ... (p022, p023, p096, p119, p120)
    └── reports/
        └── td1001_selected_pages.json     ← 선정/추출 보고서
```

---

## 관련 문서

- `td1001_selected_pages.md`: 원본 데이터 선정 기준
- `td3009_page_selector.md`: 추출 모듈 소스코드 문서
