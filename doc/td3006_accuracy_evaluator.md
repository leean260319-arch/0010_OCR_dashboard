# td3006_accuracy_evaluator.md - 소스코드: 정확도 평가 및 검증

## 문서 정보
- **문서번호**: td3006
- **분류**: 소스코드 (td3000 시리즈)
- **연결 소스**: src/td3006_accuracy_evaluator.py
- **작성일**: 2026-02-24

## 문서이력관리

| 버전 | 날짜 | 변경내용 |
|------|------|----------|
| v03 | 2026-02-26 | td0100-A: group_ocr_to_lines() 추가 (bbox 행 그루핑) |
| v02 | 2026-02-26 | td0100: calc_cer_line_aligned() 추가, calc_cer() 상한 제거 |
| v01 | 2026-02-24 | 초기 생성 |

---

## 모듈 개요

CER/WER 계산(레이어2), 이상치 탐지(레이어2), 단조성/통계 검증(레이어3) 모듈.

**의존성**: scipy

---

## 함수 목록

### calc_cer(gt, pred) → float
- Character Error Rate = Levenshtein(gt,pred) / len(gt) (내장 구현)
- 반환 범위: 0.0 이상 (삽입 과다 시 1.0 초과 가능, 상한 제거됨)

### group_ocr_to_lines(items, y_gap_ratio=0.5) → str
- OCR bbox 항목을 시각적 행으로 그루핑 (td0100-A)
- y_top 기준 정렬 → y_gap_ratio 기반 행 분리 → 행 내 x_left 정렬
- 빈 텍스트 필터링, 행 간 `\n` 연결
- 반환값을 calc_cer_line_aligned()의 pred 인자로 직접 사용

### calc_cer_line_aligned(gt, pred, verbose=False) → float | tuple
- 줄 단위 Greedy 매칭 후 CER 계산 (td0100)
- GT 각 줄마다 Pred 줄 중 편집거리 최소인 줄을 1:1 매칭
- 순서 불일치로 인한 CER 과대 측정 제거
- verbose=True: (cer, list[tuple[gt_line, pred_line]]) 반환

### calc_wer(gt, pred) → float
- Word Error Rate = word_edit_distance / len(gt_words)

### detect_anomaly(results) → dict
- confidence=0 비율 >30% OR 평균 confidence <0.2 → has_anomaly=True

### monotonicity_check(v1, v2, v3) → str
- mean(v1) < mean(v2) < mean(v3) 이면 "pass", 아니면 "warn"

### ttest_libs(cer_a, cer_b) → dict
- scipy.stats.ttest_rel + Cohen's d
- 출력: `{p_value, significant, cohens_d}`

### detect_threshold_stage(cer_by_stage) → dict
- CER>50% 첫 단계, 이전 대비 20%p 급증 단계 탐지
- 출력: `{threshold_stage, rapid_drop_stage}`

---

## 관련 테스트

`tests/test_accuracy_evaluator.py` - TC-T24~T29, TC-T100~T112 (36/36 PASS)
