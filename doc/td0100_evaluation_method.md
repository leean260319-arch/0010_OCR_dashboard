# PRD: OCR 평가 방법 개선 - 줄 단위 정렬 CER

## 문서 이력 관리

| 버전 | 날짜 | 변경 내용 | 작성자 |
|------|------|----------|--------|
| v1.0 | 2026-02-26 | 최초 작성 - oaisprd run td0100 | oaisprd |

---

## 1. 문서 관리

### 1.1 문서 정보

| 항목 | 내용 |
|------|------|
| 문서번호 | td0100 |
| 문서제목 | OCR 평가 방법 개선 - 줄 단위 정렬 CER PRD |
| 버전 | v1.0 |
| 작성일 | 2026-02-26 |
| 문서 목적 | 현재 CER 계산의 핵심 문제(텍스트 순서 불일치로 인한 과대 측정)를 해결하기 위한 줄 단위 정렬 CER 알고리즘 요구사항 정의 |
| 프로젝트 유형 | Type A (알고리즘/분석 프로젝트) |
| 연결 문서 | td3006_accuracy_evaluator.md, td4001_ocr_performance_report.md |

### 1.2 용어 정의

| 용어 | 정의 |
|------|------|
| CER | Character Error Rate. Levenshtein(GT, Pred) / len(GT). 현재 전체 문서 단위로 계산 |
| GT | Ground Truth. PyMuPDF로 PDF 텍스트 레이어에서 직접 추출한 정답 텍스트 |
| 순서 불일치 | OCR 엔진의 좌→우 블록 출력 순서와 PyMuPDF GT 추출 순서가 달라 발생하는 편집거리 과대 측정 현상 |
| 줄 단위 정렬 | GT 줄과 Pred 줄을 유사도 기반으로 1:1 매칭한 뒤 쌍별 CER을 계산하는 방법 |
| Line-CER | 줄 단위 정렬 후 계산된 CER. 순서 불일치 영향을 제거한 순수 문자 인식 오류율 |
| Greedy Match | GT 줄마다 Pred 줄 중 편집거리 최소인 줄을 탐욕적으로 1:1 매칭하는 알고리즘 |

### 1.3 참고 자료

- `doc/td4001_ocr_performance_report.md` §6.3 한계 및 특이사항 (순서 불일치 문제 기술)
- `src/td3006_accuracy_evaluator.py` (현재 calc_cer 구현)
- Kleber, M. et al. (2021). "Line-based evaluation of OCR output" — 줄 단위 CER 평가 방법론

---

## 2. 프로젝트 개요

### 2.1 배경 및 문제 정의

**근본 문제:**

td4001 §6.3에서 명시된 바와 같이, 현재 CER이 전반적으로 높은 주된 원인은 **OCR 출력 텍스트와 PDF GT 텍스트의 순서 불일치**이다.

```
GT (PyMuPDF 추출 순서):   "제목\n본문1\n본문2\n각주"
OCR (좌→우 블록 순서):    "본문1\n본문2\n제목\n각주"
```

순서만 다르고 내용은 같더라도 전체 Levenshtein 거리가 크게 증가하여 CER이 과대 측정된다.

**현재 코드의 추가 문제:**

`td3006_accuracy_evaluator.py` `calc_cer()` 함수가 `min(dist / len(gt), 1.0)`으로 CER을 **1.0으로 상한 처리**하고 있어, 삽입 과다 케이스(CER > 1.0 가능)가 잘못 집계된다.

**실험 수치로 본 영향:**

| 라이브러리 | 현재 v1 CER (전체) | 예상 Line-CER |
|-----------|:-----------------:|:------------:|
| PaddleOCR | 0.6195 | 0.35~0.45 추정 |
| EasyOCR | 0.6405 | 0.35~0.45 추정 |
| Tesseract | 0.7755 | 0.50~0.60 추정 |
| DocTR | 0.7852 | 0.55~0.65 추정 |

> 추정 근거: 차트/표 포함 PDF에서 블록 순서 섞임이 주요 오차 요인. 텍스트 위주 PDF(tax_policy)에서 CER이 약 25% 낮은 것도 동일 원인.

### 2.2 비전 및 목표

**비전:**
> OCR 정확도 지표가 "순수 문자 인식 능력"만을 반영하도록 평가 방법을 개선한다.

**목표:**

| ID | 목표 | 측정 기준 |
|----|------|---------|
| G1 | 순서 불일치로 인한 CER 과대 측정 제거 | Line-CER ≤ 현재 CER × 0.8 (정상 이미지 기준) |
| G2 | 기존 calc_cer과 하위 호환 유지 | 기존 API 시그니처 변경 없음 |
| G3 | CER 1.0 상한 제거 (실제값 반환) | calc_cer() min() 제거 |
| G4 | 줄 단위 매칭 투명성 확보 | 매칭 결과 반환 옵션 제공 |

### 2.3 범위

**In-Scope:**
- `src/td3006_accuracy_evaluator.py`에 `calc_cer_line_aligned()` 함수 추가
- `calc_cer()` 상한 처리(`min(..., 1.0)`) 제거 및 문서 수정
- 줄 단위 Greedy Match 알고리즘 구현
- 기존 테스트 유지 + 신규 테스트 추가

**Out-of-Scope:**
- 기존 JSON 결과 파일 소급 재계산 (별도 태스크)
- td4001 보고서 수치 갱신 (재실험 후 별도 태스크)
- 단어 단위(WER) 정렬 개선 (향후 과제)
- 헝가리안 알고리즘 기반 최적 매칭 (복잡도 대비 효과 검토 후 결정)

---

## 3. 사용자 및 요구사항

### 3.1 타겟 사용자

| 사용자 유형 | 설명 |
|------------|------|
| 실험자 | OCR 성능 비교 실험을 수행하는 연구자/개발자 |
| 파이프라인 | `td3008_pipeline.py`에서 평가 함수를 호출하는 자동화 코드 |

### 3.2 사용자 스토리

- As a 실험자, I want to 순서에 무관한 문자 인식 정확도를 측정하고 싶다, so that 라이브러리 간 순수 인식 능력을 공정하게 비교할 수 있다.
- As a 파이프라인, I want to 기존 calc_cer API를 유지하면서 새 함수를 선택적으로 호출하고 싶다, so that 기존 코드 변경 없이 개선 지표를 추가할 수 있다.

---

## 4. 기능 요구사항

### 4.1 기능 목록

| ID | 기능명 | 설명 | 우선순위 | 상태 |
|----|--------|------|---------|------|
| F001 | calc_cer_line_aligned() | 줄 단위 Greedy 매칭 후 CER 계산 | Must | 계획 |
| F002 | calc_cer() 상한 제거 | min(..., 1.0) 제거, 실제 CER 반환 (1.0 초과 가능) | Must | 계획 |
| F003 | 매칭 결과 반환 | verbose=True 옵션으로 줄 매칭 쌍 반환 | Should | 계획 |
| F004 | 미매칭 줄 처리 | GT 줄에 대응 Pred 줄 없을 때 CER=1.0 처리 | Must | 계획 |
| F005 | 빈 줄 필터링 | GT/Pred 공백 전처리 후 비교 | Should | 계획 |

### 4.2 알고리즘 상세 (F001)

**줄 단위 Greedy Match CER:**

```
입력: gt (str), pred (str)
출력: float (Line-CER)

1. gt_lines  = [l.strip() for l in gt.splitlines()  if l.strip()]
2. pred_lines = [l.strip() for l in pred.splitlines() if l.strip()]
3. used = set()
4. matched_pairs = []
5. for each gt_line in gt_lines:
     best_pred = argmin_{p in pred_lines \ used} levenshtein(gt_line, p)
     if levenshtein(gt_line, best_pred) / max(len(gt_line),1) < MATCH_THRESHOLD:
         matched_pairs.append((gt_line, best_pred))
         used.add(best_pred)
     else:
         matched_pairs.append((gt_line, ""))   # 미매칭 → CER=1.0
6. total_chars = sum(len(g) for g,_ in matched_pairs)
7. total_dist  = sum(levenshtein(g, p) for g,p in matched_pairs)
8. return total_dist / total_chars  (total_chars=0이면 0.0)
```

**MATCH_THRESHOLD** = 1.0 (기본값, 모든 줄을 매칭 시도)
- 임계값 없이 가장 가까운 줄을 항상 매칭 → 미매칭 케이스는 pred=""로 처리

**시간 복잡도**: O(N × M × L) — N: GT 줄 수, M: Pred 줄 수, L: 평균 줄 길이
- 8페이지 기준 N≈50, M≈60, L≈30 → 실용적 범위

### 4.3 F002 calc_cer 수정 내용

| 항목 | 현재 | 변경 |
|------|------|------|
| 반환값 상한 | `min(dist / len(gt), 1.0)` | `dist / len(gt)` (상한 제거) |
| docstring 범위 | `0.0 ~ 1.0` | `0.0 ~ 1.0 이상 가능` |

---

## 5. 기술 요구사항

### 5.1 기술 스택

| 레이어 | 기술 | 버전 |
|--------|------|------|
| 언어 | Python | 3.14.2 (.venv) |
| 핵심 알고리즘 | 내장 Levenshtein (기존 _levenshtein 재사용) | - |
| 추가 의존성 | **없음** | - |

### 5.2 구현 위치

| 파일 | 변경 내용 |
|------|---------|
| `src/td3006_accuracy_evaluator.py` | F001 함수 추가, F002 calc_cer 수정 |
| `tests/test_accuracy_evaluator.py` | TC-T100~T106 추가 |
| `doc/td3006_accuracy_evaluator.md` | 함수 목록 업데이트, 버전 업 |

### 5.3 함수 시그니처

```python
def calc_cer_line_aligned(
    gt: str,
    pred: str,
    verbose: bool = False,
) -> float | tuple[float, list[tuple[str, str]]]:
    """줄 단위 Greedy 매칭 후 CER 계산.

    Args:
        gt: 정답 문자열 (줄바꿈 포함)
        pred: 예측 문자열 (줄바꿈 포함)
        verbose: True이면 (cer, matched_pairs) 반환

    Returns:
        verbose=False: float (Line-CER)
        verbose=True:  (float, list[tuple[gt_line, pred_line]])
    """
```

---

## 6. 비기능 요구사항

### 6.1 성능

| 항목 | 요구사항 |
|------|---------|
| 1페이지 처리 시간 | < 100ms (8페이지 기준 < 1초) |
| 메모리 | 추가 의존성 없음, 기존과 동일 |

### 6.2 하위 호환성

- 기존 `calc_cer(gt, pred)` 시그니처 및 반환 타입 유지 (상한 제거는 값 변화이나 시그니처는 동일)
- `td3008_pipeline.py` 코드 수정 불필요 (새 함수는 선택적 호출)

---

## 7. 테스트 및 품질 관리

### 7.1 테스트 케이스 목록

| TC ID | 설명 | 입력 | 기대 결과 |
|-------|------|------|---------|
| TC-T100 | 동일 텍스트 (순서 동일) | gt=pred="가나\n다라" | 0.0 |
| TC-T101 | 순서 역전 (내용 동일) | gt="가나\n다라", pred="다라\n가나" | 0.0 |
| TC-T102 | 1글자 오류 (순서 동일) | gt="가나\n다라", pred="가다\n다라" | 0.25 |
| TC-T103 | 추가 줄 (Pred에 GT 없는 줄 포함) | gt="가나", pred="가나\n다라" | 0.0 (GT줄 기준) |
| TC-T104 | GT 줄 미매칭 (pred 빈값) | gt="가나\n다라", pred="" | 1.0 |
| TC-T105 | 빈 GT | gt="", pred="가나" | 0.0 |
| TC-T106 | verbose=True 반환 형식 | gt="가나\n다라", pred="다라\n가나" | (0.0, [("가나","가나"),("다라","다라")]) |
| TC-T107 | calc_cer 상한 제거 확인 | gt="가", pred="가나다라마" | 4.0 (이전: 1.0) |

### 7.2 테스트 전략

- 기존 TC-T24~T29 (calc_cer, calc_wer) 전체 통과 유지 필수
- TC-T107은 calc_cer 버그 수정 검증 (상한 제거)
- 실제 OCR JSON 데이터로 Line-CER vs 기존 CER 비교 검증 (회귀 테스트)

---

## 8. 구현 계획

### 8.1 마일스톤

| 단계 | 작업 | 완료 기준 |
|------|------|---------|
| M1 | calc_cer() 상한 제거 (F002) | TC-T107 통과 |
| M2 | calc_cer_line_aligned() 구현 (F001, F004, F005) | TC-T100~T106 통과 |
| M3 | verbose 옵션 구현 (F003) | TC-T106 통과 |
| M4 | td3006 문서 업데이트 | 버전 업 완료 |
| M5 | 실제 데이터 검증 | Line-CER ≤ 기존 CER × 0.8 (정상 이미지) |

### 8.2 작업 지시

```
oaisdev td0100 M1 → calc_cer 수정
oaisdev td0100 M2 → calc_cer_line_aligned 구현
oaisdev td0100 M3 → verbose 옵션
```

---

## 9. 미결 사항 (Open Questions)

| ID | 질문 | 영향 | 기본 결정 |
|----|------|------|---------|
| Q1 | 헝가리안 알고리즘(최적 매칭) vs Greedy 중 선택 | 정확도 vs 속도 | Greedy (실용적) |
| Q2 | MATCH_THRESHOLD 적용 여부 | 노이즈 줄 무시 | 미적용 (1.0) |
| Q3 | 소급 재계산 범위 | 기존 실험 수치 변경 | Out-of-Scope (별도 태스크) |

---

## 10. 부록

### 10.1 현재 calc_cer 코드 (변경 전)

```python
def calc_cer(gt: str, pred: str) -> float:
    if not gt:
        return 0.0 if not pred else 1.0
    dist = _levenshtein(gt, pred)
    return min(dist / len(gt), 1.0)   # ← 상한 제거 대상
```

### 10.2 관련 실험 데이터

- 텍스트 위주 PDF(tax_policy) vs 차트 혼합 PDF(population) CER 차이: ~25%
  - 차트 혼합에서 블록 순서 섞임이 더 크게 발생 → Line-CER 개선 효과 클 것으로 예측
- EasyOCR 신뢰도 0.4263 vs PaddleOCR 0.8754 → 순서 불일치 제거 후 격차 변화 주목
