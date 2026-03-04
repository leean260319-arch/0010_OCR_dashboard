"""
src/accuracy_evaluator.py - OCR 정확도 평가 및 검증 모듈
버전: v1.0 | 작성일: 2026-02-23

기능:
  - CER / WER 계산
  - 신뢰도 이상치 탐지 (레이어2)
  - 단조성 검증 (레이어3)
  - t-test 유의미성 검증 (레이어3)
  - 임계 단계 탐지 (레이어3)
"""
import math
import statistics
from pathlib import Path

from scipy import stats


# ---------------------------------------------------------------------------
# CER / WER
# ---------------------------------------------------------------------------

def _levenshtein(s1: str, s2: str) -> int:
    """문자 레벨 편집 거리 (동적 프로그래밍)."""
    if len(s1) < len(s2):
        return _levenshtein(s2, s1)
    if not s2:
        return len(s1)
    prev = list(range(len(s2) + 1))
    for i, c1 in enumerate(s1):
        curr = [i + 1]
        for j, c2 in enumerate(s2):
            curr.append(min(prev[j + 1] + 1, curr[j] + 1,
                            prev[j] + (c1 != c2)))
        prev = curr
    return prev[-1]


def calc_cer(gt: str, pred: str) -> float:
    """Character Error Rate 계산.

    CER = edit_distance(gt, pred) / len(gt)

    Args:
        gt: 정답 문자열
        pred: 예측 문자열

    Returns:
        0.0 이상의 CER (삽입 과다 시 1.0 초과 가능. gt가 빈 문자열이면 1.0 반환)
    """
    if not gt:
        return 0.0 if not pred else 1.0
    dist = _levenshtein(gt, pred)
    return dist / len(gt)


def group_ocr_to_lines(
    items: list[dict],
    y_gap_ratio: float = 0.5,
) -> str:
    """OCR bbox 항목을 시각적 행으로 그루핑하여 문자열 반환 (td0100-A).

    각 bbox의 y_top 기준으로 정렬 후, 이전 행의 y_bottom과의 차이가
    현재 bbox 높이의 y_gap_ratio 배를 초과하면 새 행으로 분리한다.
    같은 행 내에서는 x_left 기준으로 정렬한 뒤 공백으로 연결한다.

    Args:
        items: OCR 결과 dict 리스트. 각 항목은 'text'와 'bbox' 키를 가짐.
               bbox 형식: [[x1,y1],[x2,y2],[x3,y3],[x4,y4]]
        y_gap_ratio: 새 행 판단 임계값 (bbox 높이의 배수, 기본 0.5)

    Returns:
        행 그루핑된 텍스트. 각 행은 '\\n'으로 구분.
    """
    if not items:
        return ""

    def y_top(item): return min(pt[1] for pt in item["bbox"])
    def y_bot(item): return max(pt[1] for pt in item["bbox"])
    def x_left(item): return min(pt[0] for pt in item["bbox"])

    sorted_items = sorted(items, key=y_top)

    rows: list[list[dict]] = []
    current_row: list[dict] = [sorted_items[0]]
    current_y_bot = y_bot(sorted_items[0])

    for item in sorted_items[1:]:
        item_y_top = y_top(item)
        item_height = max(1, y_bot(item) - item_y_top)
        if item_y_top > current_y_bot - item_height * (1 - y_gap_ratio):
            rows.append(current_row)
            current_row = [item]
            current_y_bot = y_bot(item)
        else:
            current_row.append(item)
            current_y_bot = max(current_y_bot, y_bot(item))

    rows.append(current_row)

    lines = []
    for row in rows:
        row_sorted = sorted(row, key=x_left)
        text = " ".join(it["text"] for it in row_sorted if it.get("text", "").strip())
        if text.strip():
            lines.append(text)

    return "\n".join(lines)


def calc_cer_line_aligned(
    gt: str,
    pred: str,
    verbose: bool = False,
) -> "float | tuple[float, list[tuple[str, str]]]":
    """줄 단위 Greedy 매칭 후 CER 계산 (td0100).

    GT 각 줄마다 Pred 줄 중 편집거리가 최소인 줄을 1:1 매칭한 뒤
    쌍별 CER을 합산한다. 순서 불일치로 인한 CER 과대 측정을 제거한다.

    Args:
        gt: 정답 문자열 (줄바꿈 포함)
        pred: 예측 문자열 (줄바꿈 포함)
        verbose: True이면 (cer, matched_pairs) 튜플 반환

    Returns:
        verbose=False: float (Line-CER, 0.0 이상)
        verbose=True:  (float, list[tuple[gt_line, pred_line]])
    """
    gt_lines = [l.strip() for l in gt.splitlines() if l.strip()]
    pred_lines = [l.strip() for l in pred.splitlines() if l.strip()]

    if not gt_lines:
        return (0.0, []) if verbose else 0.0

    used: set[int] = set()
    pairs: list[tuple[str, str]] = []

    for gt_line in gt_lines:
        best_idx = -1
        best_dist = len(gt_line) + 1
        for i, p_line in enumerate(pred_lines):
            if i in used:
                continue
            d = _levenshtein(gt_line, p_line)
            if d < best_dist:
                best_dist = d
                best_idx = i
        if best_idx >= 0:
            pairs.append((gt_line, pred_lines[best_idx]))
            used.add(best_idx)
        else:
            pairs.append((gt_line, ""))

    total_chars = sum(len(g) for g, _ in pairs)
    total_dist = sum(_levenshtein(g, p) for g, p in pairs)
    cer = total_dist / total_chars if total_chars > 0 else 0.0

    return (cer, pairs) if verbose else cer


def calc_wer(gt: str, pred: str) -> float:
    """Word Error Rate 계산.

    WER = word_edit_distance(gt, pred) / len(gt_words)

    Args:
        gt: 정답 문자열
        pred: 예측 문자열

    Returns:
        0.0 이상의 WER
    """
    gt_words = gt.split()
    pred_words = pred.split()
    if not gt_words:
        return 0.0 if not pred_words else 1.0
    dist = _levenshtein_words(gt_words, pred_words)
    return dist / len(gt_words)


def _levenshtein_words(w1: list, w2: list) -> int:
    """단어 레벨 편집 거리."""
    if len(w1) < len(w2):
        return _levenshtein_words(w2, w1)
    if not w2:
        return len(w1)
    prev = list(range(len(w2) + 1))
    for i, word1 in enumerate(w1):
        curr = [i + 1]
        for j, word2 in enumerate(w2):
            curr.append(min(prev[j + 1] + 1, curr[j] + 1,
                            prev[j] + (word1 != word2)))
        prev = curr
    return prev[-1]


# ---------------------------------------------------------------------------
# 레이어2: 신뢰도 이상치 탐지
# ---------------------------------------------------------------------------

ZERO_CONF_THRESHOLD = 0.30   # 30% 이상이 confidence=0 이면 이상
LOW_AVG_THRESHOLD = 0.20     # 평균 confidence < 0.2 이면 이상


def detect_anomaly(results: list[dict]) -> dict:
    """OCR 결과 신뢰도 이상치 탐지.

    Args:
        results: 공통 스키마 dict 리스트 (confidence 필드 필수)

    Returns:
        {has_anomaly: bool, reasons: list[str]}
    """
    reasons = []

    if not results:
        reasons.append("empty_results")
        return {"has_anomaly": True, "reasons": reasons}

    confs = [r["confidence"] for r in results]
    zero_count = sum(1 for c in confs if c == 0.0)
    zero_ratio = zero_count / len(confs)
    avg_conf = statistics.mean(confs)

    if zero_ratio > ZERO_CONF_THRESHOLD:
        reasons.append(f"high_zero_confidence_ratio: {zero_ratio:.2f}")

    if avg_conf < LOW_AVG_THRESHOLD:
        reasons.append(f"low_avg_confidence: {avg_conf:.3f}")

    return {"has_anomaly": len(reasons) > 0, "reasons": reasons}


# ---------------------------------------------------------------------------
# 레이어3: 비교 검증
# ---------------------------------------------------------------------------

def monotonicity_check(
    v1: list[float],
    v2: list[float],
    v3: list[float],
) -> str:
    """버전 간 CER 단조 증가 검증 (v1.0 < v2.0 < v3.0).

    Args:
        v1: v1.0 CER 목록
        v2: v2.0 CER 목록
        v3: v3.0 CER 목록

    Returns:
        'pass' 또는 'warn'
    """
    m1 = statistics.mean(v1)
    m2 = statistics.mean(v2)
    m3 = statistics.mean(v3)
    if m1 < m2 < m3:
        return "pass"
    return "warn"


def ttest_libs(cer_a: list[float], cer_b: list[float]) -> dict:
    """두 라이브러리 CER 분포의 통계적 유의미성 검증.

    Args:
        cer_a: 라이브러리 A의 CER 목록
        cer_b: 라이브러리 B의 CER 목록

    Returns:
        {p_value, significant, cohens_d}
    """
    t_stat, p_value = stats.ttest_rel(cer_a, cer_b)
    significant = bool(p_value < 0.05)

    # Cohen's d
    diff = [a - b for a, b in zip(cer_a, cer_b)]
    mean_diff = statistics.mean(diff)
    std_diff = statistics.stdev(diff) if len(diff) > 1 else 0.0
    cohens_d = abs(mean_diff / std_diff) if std_diff > 0 else 0.0

    return {
        "p_value": float(p_value),
        "significant": significant,
        "cohens_d": float(cohens_d),
    }


CER_THRESHOLD = 0.50          # 임계 단계: CER > 50%
RAPID_DROP_DELTA = 0.20       # 급격한 성능 저하: 이전 대비 CER 20%p 이상 증가


def detect_threshold_stage(cer_by_stage: list[float]) -> dict:
    """CER 임계 단계 및 급격한 성능 저하 단계 탐지.

    Args:
        cer_by_stage: 단계별 CER 목록 (index=0이 stage 1)

    Returns:
        {threshold_stage: int|None, rapid_drop_stage: int|None}
    """
    threshold_stage = None
    for i, cer in enumerate(cer_by_stage):
        if cer > CER_THRESHOLD:
            threshold_stage = i + 1  # 1-based
            break

    rapid_drop_stage = None
    for i in range(1, len(cer_by_stage)):
        if cer_by_stage[i] - cer_by_stage[i - 1] > RAPID_DROP_DELTA:
            rapid_drop_stage = i + 1  # 1-based
            break

    return {
        "threshold_stage": threshold_stage,
        "rapid_drop_stage": rapid_drop_stage,
    }
