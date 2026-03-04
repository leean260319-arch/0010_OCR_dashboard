# td3011_line_aligned_cer.md - 단위개발문서: 줄 정렬 CER 파이프라인 적용

## 문서 정보

| 항목 | 내용 |
|------|------|
| 문서번호 | td3011 |
| 분류 | 단위개발문서 (td3x11 시리즈) |
| 연결 소스 | src/td3006_accuracy_evaluator.py, tmp/run_validation_reports.py |
| 작성일 | 2026-03-03 |

## 문서이력관리

| 버전 | 날짜 | 변경내용 |
|------|------|----------|
| v01 | 2026-03-03 | 최초 작성: calc_cer_line_aligned 파이프라인 적용 (T39/T40) |

---

## 1. 개요

### 1.1 목적

OCR 결과의 블록 출력 순서 불일치로 인한 CER 과대 측정 문제를 해결한다.
기존 `calc_cer`(단순 문자 편집거리)를 `calc_cer_line_aligned`(y좌표 정렬 + 줄 Greedy 매칭)로 교체하여
파이프라인 전반의 정확도 측정 신뢰성을 높인다.

### 1.2 배경

EasyOCR 등 OCR 라이브러리는 바운딩박스 단위로 텍스트를 추출하며, 출력 순서가 GT(ground truth) 텍스트
순서와 다를 수 있다. 기존 `calc_cer`는 전체 텍스트를 단순 연결하여 비교하므로 이 순서 불일치가
CER에 그대로 반영되어 실제 인식 오류보다 높은 값이 측정된다.

`calc_cer_line_aligned`는 OCR 결과를 y좌표 기준으로 정렬한 뒤 GT의 각 줄과 편집거리 기준 최적 매칭을
수행하여 순서 불일치 패널티를 제거한다.

### 1.3 실험 결과 (tmp/compare_cer_line.py)

| 라이브러리 | calc_cer | calc_cer_line_aligned | 개선율 |
|-----------|----------|-----------------------|--------|
| EasyOCR   | 약 0.67  | 약 0.59               | +12%   |
| Tesseract | 약 0.76  | 약 0.68               | +10.3% |
| DocTR     | 약 0.85  | 약 0.79               | +6.8%  |

---

## 2. 구현 상세

### 2.1 변경 대상

| 파일 | 변경 유형 | 내용 |
|------|----------|------|
| `tmp/run_validation_reports.py` | 수정 | T39: load_ocr_text → y정렬 개행 연결 |
| `tmp/run_validation_reports.py` | 수정 | T40: calc_cer → calc_cer_line_aligned |

### 2.2 T39 - load_ocr_text 변경

**변경 전** (단순 공백 연결):
```python
def load_ocr_text(json_path: Path) -> str:
    data = json.loads(json_path.read_text(encoding="utf-8"))
    return " ".join(item["text"] for item in data if item.get("text", "").strip())
```

**변경 후** (y좌표 정렬 + 개행 연결):
```python
def load_ocr_text(json_path: Path) -> str:
    data = json.loads(json_path.read_text(encoding="utf-8"))
    items = [item for item in data if item.get("text", "").strip()]
    sorted_items = sorted(items, key=lambda x: min(p[1] for p in x["bbox"]) if x.get("bbox") else 0)
    return "\n".join(item["text"] for item in sorted_items)
```

**효과**: GT 텍스트(PDF 텍스트 레이어, 상→하 순서)와 동일한 방향으로 OCR 텍스트를 정렬.
`calc_cer_line_aligned`의 줄 매칭 품질 향상.

### 2.3 T40 - calc_cer_line_aligned 적용

**변경 전**:
```python
from td3006_accuracy_evaluator import (
    calc_cer, calc_wer, ...
)
...
cer_val = calc_cer(gt_text, ocr_text) if gt_text else 1.0
```

**변경 후**:
```python
from td3006_accuracy_evaluator import (
    calc_cer_line_aligned, calc_wer, ...
)
...
cer_val = calc_cer_line_aligned(gt_text, ocr_text) if gt_text else 1.0
```

**적용 위치**: T26 result_validation 루프, T33 ver_subdir_cer 함수 내부 2곳.

### 2.4 LIBS 확장

기존 `["easy", "doctr"]` → `["easy", "doctr", "tesseract", "paddle"]`

S07(Tesseract), S09(PaddleOCR) 실행 완료로 모든 4종 라이브러리 결과 JSON이 존재하므로
검증 파이프라인을 4종 전체로 확장한다.

---

## 3. 관련 함수 (src/td3006_accuracy_evaluator.py)

### calc_cer_line_aligned(gt, pred, verbose=False)

```
입력:
  gt   - GT 텍스트 (줄바꿈 구분)
  pred - OCR 텍스트 (y정렬 후 줄바꿈 구분)
처리:
  1. gt/pred를 splitlines() → 빈 줄 제거
  2. GT 각 줄에 대해 편집거리 최소인 pred 줄을 Greedy 1:1 매칭
  3. 매칭된 쌍의 (편집거리 합) / (GT 문자 합) = CER
반환:
  verbose=False: float (CER)
  verbose=True : (float, list[tuple[str,str]])
```

---

## 4. 검증 방법

```bash
# tmp/compare_cer_line.py 로 calc_cer vs calc_cer_line_aligned 비교 확인
cd C:/Users/atoz/Desktop/lab/ocr_test/a2z_ocr
PYTHONPATH=src .venv/Scripts/python.exe tmp/compare_cer_line.py

# run_validation_reports.py 실행하여 result_validation_*.json CER 값 확인
PYTHONPATH=src .venv/Scripts/python.exe tmp/run_validation_reports.py
```

---

## 5. 태스크 추적

| Task | 설명 | 상태 |
|------|------|------|
| T39 | load_ocr_text → y정렬 + 개행 연결 방식으로 변경 | 완료 |
| T40 | calc_cer → calc_cer_line_aligned 교체 (run_validation_reports.py) | 완료 |
