"""
tests/test_accuracy_evaluator.py - accuracy_evaluator 모듈 단위 테스트
TC-T24~T29, T31, TC-T100~T107 (td0100: 줄 단위 정렬 CER), TC-T108~T112 (td0100-A: bbox 행 그루핑)

CER/WER 계산, 이상치 탐지, 단조성 검증, t-test, 임계 단계 탐지.
외부 의존성(scipy)은 실제 라이브러리 사용 (수치 검증).
"""
import sys
import pytest
from pathlib import Path

PROJECT_ROOT = Path(__file__).parent.parent
sys.path.insert(0, str(PROJECT_ROOT / "src"))


class TestCalcCer:
    """CER 계산 검증 (TC-T24)"""

    def test_identical_strings(self):
        """TC-T24-1: 동일 문자열 CER=0.0"""
        from td3006_accuracy_evaluator import calc_cer
        assert calc_cer("안녕하세요", "안녕하세요") == 0.0

    def test_one_deletion(self):
        """TC-T24-2: 1자 삭제 CER=1/5=0.2"""
        from td3006_accuracy_evaluator import calc_cer
        result = calc_cer("hello", "helo")
        assert abs(result - 0.2) < 0.001

    def test_completely_different(self):
        """TC-T24-3: 완전 불일치 CER=1.0"""
        from td3006_accuracy_evaluator import calc_cer
        result = calc_cer("abc", "xyz")
        assert result == pytest.approx(1.0, abs=0.001)

    def test_empty_pred(self):
        """TC-T24-4: 예측 빈 문자열 CER=1.0"""
        from td3006_accuracy_evaluator import calc_cer
        result = calc_cer("hello", "")
        assert result == pytest.approx(1.0, abs=0.001)

    def test_cer_range(self):
        """TC-T24-5: CER 값이 0 이상 (상한 없음, 1.0 초과 가능)"""
        from td3006_accuracy_evaluator import calc_cer
        result = calc_cer("테스트 문장입니다", "테스트 문장 입니다")
        assert result >= 0.0


class TestCalcWer:
    """WER 계산 검증 (TC-T24)"""

    def test_identical_sentences(self):
        """TC-T24-6: 동일 문장 WER=0.0"""
        from td3006_accuracy_evaluator import calc_wer
        assert calc_wer("hello world", "hello world") == 0.0

    def test_one_word_deleted(self):
        """TC-T24-7: 단어 1개 삭제 WER=0.5 (2단어 중 1개)"""
        from td3006_accuracy_evaluator import calc_wer
        result = calc_wer("hello world", "hello")
        assert abs(result - 0.5) < 0.001

    def test_wer_range(self):
        """TC-T24-8: WER 값이 0~1+ 범위"""
        from td3006_accuracy_evaluator import calc_wer
        result = calc_wer("사과 바나나 포도", "레몬")
        assert result >= 0.0


class TestDetectAnomaly:
    """신뢰도 이상치 탐지 검증 (TC-T25)"""

    def test_high_zero_confidence(self):
        """TC-T25-1: confidence=0 비율 30% 초과 시 has_anomaly=True"""
        from td3006_accuracy_evaluator import detect_anomaly
        results = [{"confidence": 0.0}] * 4 + [{"confidence": 0.9}] * 6
        anomaly = detect_anomaly(results)
        assert anomaly["has_anomaly"] is True

    def test_normal_confidence(self):
        """TC-T25-2: 정상 confidence 분포 시 has_anomaly=False"""
        from td3006_accuracy_evaluator import detect_anomaly
        results = [{"confidence": 0.8}] * 10
        anomaly = detect_anomaly(results)
        assert anomaly["has_anomaly"] is False

    def test_empty_results(self):
        """TC-T25-3: 빈 결과 리스트 → has_anomaly=True"""
        from td3006_accuracy_evaluator import detect_anomaly
        anomaly = detect_anomaly([])
        assert anomaly["has_anomaly"] is True

    def test_low_avg_confidence(self):
        """TC-T25-4: 평균 confidence < 0.2 → has_anomaly=True"""
        from td3006_accuracy_evaluator import detect_anomaly
        results = [{"confidence": 0.1}] * 5
        anomaly = detect_anomaly(results)
        assert anomaly["has_anomaly"] is True

    def test_returns_required_keys(self):
        """TC-T25-5: 반환 dict에 has_anomaly, reasons 포함"""
        from td3006_accuracy_evaluator import detect_anomaly
        result = detect_anomaly([{"confidence": 0.9}] * 5)
        assert "has_anomaly" in result
        assert "reasons" in result


class TestMonotonicityCheck:
    """단조성 검증 (TC-T27)"""

    def test_monotone_increasing_pass(self):
        """TC-T27-1: 단조 증가 시 'pass' 반환"""
        from td3006_accuracy_evaluator import monotonicity_check
        v1 = [0.1, 0.2]   # mean=0.15
        v2 = [0.3, 0.4]   # mean=0.35
        v3 = [0.5, 0.6]   # mean=0.55
        assert monotonicity_check(v1, v2, v3) == "pass"

    def test_non_monotone_warn(self):
        """TC-T27-2: 단조성 위반 시 'warn' 반환"""
        from td3006_accuracy_evaluator import monotonicity_check
        v1 = [0.5, 0.6]   # mean=0.55
        v2 = [0.3, 0.4]   # mean=0.35 (감소)
        v3 = [0.7, 0.8]   # mean=0.75
        assert monotonicity_check(v1, v2, v3) == "warn"


class TestTtestLibs:
    """t-test 유의미성 검증 (TC-T28)"""

    def test_returns_required_keys(self):
        """TC-T28-1: 반환 dict에 p_value, significant, cohens_d 포함"""
        from td3006_accuracy_evaluator import ttest_libs
        cer_a = [0.1, 0.15, 0.12, 0.13, 0.11]
        cer_b = [0.4, 0.45, 0.42, 0.43, 0.41]
        result = ttest_libs(cer_a, cer_b)
        assert {"p_value", "significant", "cohens_d"}.issubset(result.keys())

    def test_p_value_range(self):
        """TC-T28-2: p_value가 0~1 범위"""
        from td3006_accuracy_evaluator import ttest_libs
        cer_a = [0.1, 0.15, 0.12]
        cer_b = [0.4, 0.45, 0.42]
        result = ttest_libs(cer_a, cer_b)
        assert 0.0 <= result["p_value"] <= 1.0

    def test_clearly_different_significant(self):
        """TC-T28-3: 명확히 다른 분포는 significant=True"""
        from td3006_accuracy_evaluator import ttest_libs
        cer_a = [0.1] * 10
        cer_b = [0.9] * 10
        result = ttest_libs(cer_a, cer_b)
        assert result["significant"] is True

    def test_cohens_d_positive(self):
        """TC-T28-4: Cohen's d가 양수"""
        from td3006_accuracy_evaluator import ttest_libs
        cer_a = [0.1, 0.1, 0.1]
        cer_b = [0.5, 0.5, 0.5]
        result = ttest_libs(cer_a, cer_b)
        assert result["cohens_d"] >= 0.0


class TestDetectThresholdStage:
    """임계 단계 탐지 검증 (TC-T29)"""

    def test_threshold_stage_detected(self):
        """TC-T29-1: CER 50% 초과 첫 단계 탐지"""
        from td3006_accuracy_evaluator import detect_threshold_stage
        cer_by_stage = [0.1, 0.3, 0.55, 0.7, 0.9]
        result = detect_threshold_stage(cer_by_stage)
        assert "threshold_stage" in result
        assert result["threshold_stage"] == 3  # 1-based index

    def test_no_threshold(self):
        """TC-T29-2: CER이 50% 미만이면 threshold_stage=None"""
        from td3006_accuracy_evaluator import detect_threshold_stage
        cer_by_stage = [0.1, 0.2, 0.3, 0.4, 0.45]
        result = detect_threshold_stage(cer_by_stage)
        assert result["threshold_stage"] is None

    def test_rapid_drop_detected(self):
        """TC-T29-3: 이전 단계 대비 CER 20%p 급증 단계 탐지"""
        from td3006_accuracy_evaluator import detect_threshold_stage
        cer_by_stage = [0.1, 0.1, 0.35, 0.5, 0.6]
        # 2→3: 0.25 증가 > 0.20 임계
        result = detect_threshold_stage(cer_by_stage)
        assert "rapid_drop_stage" in result
        assert result["rapid_drop_stage"] == 3  # 1-based

    def test_returns_required_keys(self):
        """TC-T29-4: 반환 dict에 threshold_stage, rapid_drop_stage 포함"""
        from td3006_accuracy_evaluator import detect_threshold_stage
        result = detect_threshold_stage([0.1, 0.2, 0.3, 0.4, 0.5])
        assert "threshold_stage" in result
        assert "rapid_drop_stage" in result


# ---------------------------------------------------------------------------
# td0100: 줄 단위 정렬 CER (TC-T100~T107)
# ---------------------------------------------------------------------------

class TestCalcCerLineAligned:
    """줄 단위 정렬 CER 검증 (TC-T100~T106)"""

    def test_identical_same_order(self):
        """TC-T100: 동일 텍스트, 순서 동일 → CER=0.0"""
        from td3006_accuracy_evaluator import calc_cer_line_aligned
        assert calc_cer_line_aligned("가나\n다라", "가나\n다라") == pytest.approx(0.0)

    def test_same_content_reversed_order(self):
        """TC-T101: 내용 동일, 줄 순서 역전 → CER=0.0 (순서 불일치 해소)"""
        from td3006_accuracy_evaluator import calc_cer_line_aligned
        assert calc_cer_line_aligned("가나\n다라", "다라\n가나") == pytest.approx(0.0)

    def test_one_char_error(self):
        """TC-T102: 1글자 오류, 총 4자 → CER=0.25"""
        from td3006_accuracy_evaluator import calc_cer_line_aligned
        result = calc_cer_line_aligned("가나\n다라", "가다\n다라")
        assert result == pytest.approx(0.25, abs=0.001)

    def test_extra_pred_line(self):
        """TC-T103: Pred에 GT에 없는 줄 추가 → GT 기준이므로 CER=0.0"""
        from td3006_accuracy_evaluator import calc_cer_line_aligned
        result = calc_cer_line_aligned("가나", "가나\n다라")
        assert result == pytest.approx(0.0)

    def test_empty_pred(self):
        """TC-T104: Pred 빈 문자열 → 전체 미매칭 → CER=1.0"""
        from td3006_accuracy_evaluator import calc_cer_line_aligned
        result = calc_cer_line_aligned("가나\n다라", "")
        assert result == pytest.approx(1.0, abs=0.001)

    def test_empty_gt(self):
        """TC-T105: GT 빈 문자열 → CER=0.0"""
        from td3006_accuracy_evaluator import calc_cer_line_aligned
        assert calc_cer_line_aligned("", "가나") == pytest.approx(0.0)

    def test_verbose_returns_tuple(self):
        """TC-T106: verbose=True → (float, list[tuple]) 반환"""
        from td3006_accuracy_evaluator import calc_cer_line_aligned
        result = calc_cer_line_aligned("가나\n다라", "다라\n가나", verbose=True)
        assert isinstance(result, tuple)
        cer, pairs = result
        assert isinstance(cer, float)
        assert isinstance(pairs, list)
        assert cer == pytest.approx(0.0)
        assert len(pairs) == 2


class TestGroupOcrToLines:
    """bbox 행 그루핑 검증 (TC-T108~T112)"""

    @staticmethod
    def _item(text, x, y, w=100, h=30):
        return {"text": text, "bbox": [[x,y],[x+w,y],[x+w,y+h],[x,y+h]]}

    def test_same_row_grouped(self):
        """TC-T108: 같은 y대 bbox → 한 줄로 합침"""
        from td3006_accuracy_evaluator import group_ocr_to_lines
        items = [self._item("가나", 100, 50), self._item("다라", 250, 55)]
        lines = group_ocr_to_lines(items).splitlines()
        assert len(lines) == 1
        assert "가나" in lines[0] and "다라" in lines[0]

    def test_different_rows_separated(self):
        """TC-T109: y 차이 큰 bbox → 다른 줄로 분리"""
        from td3006_accuracy_evaluator import group_ocr_to_lines
        items = [self._item("1행", 100, 50), self._item("2행", 100, 200)]
        lines = group_ocr_to_lines(items).splitlines()
        assert len(lines) == 2

    def test_within_row_x_sorted(self):
        """TC-T110: 같은 행 내 x좌표 순으로 정렬"""
        from td3006_accuracy_evaluator import group_ocr_to_lines
        items = [self._item("오른쪽", 400, 50), self._item("왼쪽", 50, 50)]
        line = group_ocr_to_lines(items).splitlines()[0]
        assert line.index("왼쪽") < line.index("오른쪽")

    def test_empty_text_filtered(self):
        """TC-T111: 공백만 있는 bbox 제거"""
        from td3006_accuracy_evaluator import group_ocr_to_lines
        items = [self._item("가나", 100, 50), self._item("   ", 200, 50)]
        result = group_ocr_to_lines(items)
        assert "가나" in result
        assert result.count("가나") == 1

    def test_empty_items(self):
        """TC-T112: 빈 items → 빈 문자열 반환"""
        from td3006_accuracy_evaluator import group_ocr_to_lines
        assert group_ocr_to_lines([]) == ""


class TestCalcCerNoCap:
    """calc_cer 상한 제거 검증 (TC-T107)"""

    def test_cer_exceeds_one(self):
        """TC-T107: 삽입 과다 시 CER > 1.0 반환 (상한 제거)"""
        from td3006_accuracy_evaluator import calc_cer
        # GT="가" (1자), Pred="가나다라마" (5자) → dist=4 → CER=4.0
        result = calc_cer("가", "가나다라마")
        assert result == pytest.approx(4.0, abs=0.001)
