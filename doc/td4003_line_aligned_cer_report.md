# td4003_line_aligned_cer_report.md - 줄 정렬 CER 파이프라인 적용 보고서

## 문서 정보

| 항목 | 내용 |
|------|------|
| 문서번호 | td4003 |
| 분류 | 최종 보고서 (td4000 시리즈) |
| 작성일 | 2026-03-03 |
| 전제 보고서 | td4002_bok_ocr_report.md (4 PDF 합산 실험) |
| 연결 문서 | td3011_line_aligned_cer.md, td0100_evaluation_method.md |
| 연결 데이터 | data/output/reports/result_validation_{lib}.json |

## 문서이력관리

| 버전 | 날짜 | 변경내용 |
|------|------|----------|
| v01 | 2026-03-03 | 초기 생성 - S11 완료: calc_cer_line_aligned 파이프라인 적용, CER 개선 결과 정리 |

---

## 1. 실험 개요

| 항목 | 내용 |
|------|------|
| 목적 | OCR 블록 순서 불일치로 인한 CER 과대 측정 문제 해소 |
| 핵심 변경 | `calc_cer` (단순 편집거리) → `calc_cer_line_aligned` (y좌표 정렬 + Greedy 줄 매칭) |
| 대상 파이프라인 | `tmp/run_validation_reports.py` (T26 result_validation 루프, T33 ver_subdir_cer 함수) |
| 적용 범위 | 4종 라이브러리 (EasyOCR, DocTR, Tesseract, PaddleOCR), 4 PDF, 32페이지 |
| 스프린트 | S11 (2026-03-03 완료) |
| 관련 태스크 | T39 (load_ocr_text y정렬), T40 (calc_cer_line_aligned 교체) |

---

## 2. 문제 배경

### 2.1 기존 방식의 한계 (calc_cer)

OCR 라이브러리는 바운딩박스 단위로 텍스트를 추출하며, 출력 순서가 GT(ground truth)와 다를 수 있다.
기존 `calc_cer`는 전체 텍스트를 단순 연결(공백 구분)하여 Levenshtein 편집거리를 계산하므로,
블록 순서 불일치가 CER에 직접 반영되어 실제 인식 오류보다 높은 값이 측정된다.

```
예시)
GT:  "가나다 / 라마바"  →  연결: "가나다 라마바"
OCR: "라마바 / 가나다"  →  연결: "라마바 가나다"
calc_cer 결과: CER > 0  (실제 인식 오류 없음에도 순서 불일치로 오류 측정)
```

### 2.2 개선 방식 (calc_cer_line_aligned)

```
처리 흐름:
1. load_ocr_text: OCR JSON bbox의 y좌표 기준 정렬 → "\n" 연결
2. calc_cer_line_aligned: GT 각 줄에 대해 편집거리 최소인 pred 줄을 Greedy 1:1 매칭
3. 매칭된 쌍의 (편집거리 합) / (GT 문자 합) = CER
```

GT 텍스트(PDF 텍스트 레이어, 상→하 순서)와 동일한 방향으로 OCR 텍스트를 정렬하여
순서 불일치 패널티를 완전히 제거한다.

---

## 3. 구현 변경 내역

### 3.1 T39 - load_ocr_text 변경

| 항목 | 변경 전 | 변경 후 |
|------|---------|---------|
| 정렬 기준 | 없음 (원본 순서) | bbox y좌표 오름차순 |
| 연결 방식 | 공백(" ") | 개행("\n") |
| 목적 | 단순 텍스트 추출 | calc_cer_line_aligned 줄 매칭 품질 향상 |

**변경 후 코드** (`tmp/run_validation_reports.py`):
```python
def load_ocr_text(json_path: Path) -> str:
    data = json.loads(json_path.read_text(encoding="utf-8"))
    items = [item for item in data if item.get("text", "").strip()]
    sorted_items = sorted(items, key=lambda x: min(p[1] for p in x["bbox"]) if x.get("bbox") else 0)
    return "\n".join(item["text"] for item in sorted_items)
```

### 3.2 T40 - calc_cer_line_aligned 교체

| 항목 | 변경 전 | 변경 후 |
|------|---------|---------|
| import | `calc_cer` | `calc_cer_line_aligned` |
| CER 계산 | `calc_cer(gt_text, ocr_text)` | `calc_cer_line_aligned(gt_text, ocr_text)` |
| 적용 위치 | T26 루프, T33 함수 내부 2곳 | 동일 2곳 교체 |

### 3.3 LIBS 확장

| 변경 전 | 변경 후 |
|---------|---------|
| `["easy", "doctr"]` | `["easy", "doctr", "tesseract", "paddle"]` |

S07(Tesseract), S09(PaddleOCR) 실행 완료로 4종 전체 OCR 결과 JSON이 존재하므로
검증 파이프라인을 4종 전체로 확장.

---

## 4. CER 개선 효과

### 4.1 calc_cer vs calc_cer_line_aligned 비교 (NABO PDF 기준)

| 라이브러리 | calc_cer (기존) | calc_cer_line_aligned (개선) | 개선율 |
|-----------|----------------|------------------------------|--------|
| EasyOCR   | 약 0.67        | 약 0.59                      | +12.0% |
| Tesseract | 약 0.76        | 약 0.68                      | +10.3% |
| DocTR     | 약 0.85        | 약 0.79                      | +6.8%  |

> 출처: `tmp/compare_cer_line.py` 실험 (td3011 참조)

### 4.2 4 PDF 합산 최종 CER 결과 (calc_cer_line_aligned 적용)

| 라이브러리 | v1 (정상) | v2 (중간 노이즈/왜곡) | v3 (극심 노이즈/왜곡) | 전체 평균 |
|-----------|----------|--------------------|---------------------|---------|
| PaddleOCR | 0.5241   | 0.6894             | 0.7976              | 0.7191  |
| EasyOCR   | 0.5311   | 0.7214             | 0.7465              | 0.7114  |
| DocTR     | 0.8014   | 0.8354             | 0.8761              | 0.8497  |
| Tesseract | 0.7354   | 0.8736             | 0.9481              | 0.8914  |

> 대상: NABO 2종 + BOK 2종, 32페이지, 4 × 9버전 = 288 JSON/lib

### 4.3 라이브러리 순위 (v1 정상 이미지 기준)

| 순위 | 라이브러리 | v1 CER | 비고 |
|------|-----------|--------|------|
| 1위 | PaddleOCR | 0.5241 | 최고 성능 (EasyOCR와 통계적 비유의미 차이) |
| 2위 | EasyOCR   | 0.5311 | PaddleOCR와 p=0.3861 (동등 수준) |
| 3위 | Tesseract | 0.7354 | |
| 4위 | DocTR     | 0.8014 | |

---

## 5. 통계 검증 결과

| 검증 항목 | 결과 | 해석 |
|----------|------|------|
| EasyOCR vs PaddleOCR (v1) | p=0.3861, not significant | 4 PDF 기준 두 라이브러리 성능 동등 |
| 단조성 (v1 < v2 < v3) | 4종 모두 pass | 노이즈 강도에 따라 CER 단조 증가 확인 |
| 임계 단계 탐지 | v2→v3 구간 급증 (4종 공통) | 극심 노이즈 구간이 임계 단계 |

---

## 6. 신규 추가 함수 (src/td3006_accuracy_evaluator.py)

| 함수 | 역할 |
|------|------|
| `calc_cer_line_aligned(gt, pred, verbose)` | y정렬 + Greedy 줄 매칭 CER 계산 |
| `group_ocr_to_lines(items)` | bbox 행 그루핑 (같은 y대 항목을 한 줄로 합침) |

---

## 7. 테스트 현황

| 항목 | 내용 |
|------|------|
| 신규 테스트 케이스 | TC-T100~T112 (13개) |
| TC-T100~T106 | calc_cer_line_aligned 검증 |
| TC-T107 | calc_cer 상한 제거 검증 (CER > 1.0 허용) |
| TC-T108~T112 | group_ocr_to_lines bbox 행 그루핑 검증 |
| 전체 테스트 결과 | **107 PASS, 3 SKIPPED** (2026-03-03) |

---

## 8. 산출물

| 파일 | 내용 |
|------|------|
| `src/td3006_accuracy_evaluator.py` | calc_cer_line_aligned, group_ocr_to_lines 추가 |
| `tmp/run_validation_reports.py` | load_ocr_text 개선, calc_cer 교체, LIBS 4종 확장 |
| `doc/td3011_line_aligned_cer.md` | 단위개발문서 (T39/T40 상세) |
| `doc/d0001_prd.md` | v1.9: F017 줄 정렬 CER 요구사항 추가 |
| `doc/d0002_plan.md` | v3.1: S11 스프린트, T39/T40 태스크 추가 |
| `doc/d0003_test.md` | v06: TC-T100~T112 문서화 |
| `data/output/reports/result_validation_{lib}.json` | 4종 라이브러리 검증 결과 (calc_cer_line_aligned 기준) |

---

## 9. 관련 문서

- `td3011_line_aligned_cer.md`: T39/T40 구현 상세
- `td0100_evaluation_method.md`: CER/WER 평가 방법론
- `td4001_ocr_performance_report.md`: NABO PDF 기반 최초 실험
- `td4002_bok_ocr_report.md`: BOK PDF 확장 실험 (4 PDF 합산)
