"""
tests/test_input_validator.py - input_validator 모듈 단위 테스트
TC-T22

입력 검증 로직 검증: 파일 존재, 이미지 해상도, GT 글자 수 필터.
"""
import json
import sys
import pytest
import numpy as np
import cv2
from pathlib import Path

PROJECT_ROOT = Path(__file__).parent.parent
sys.path.insert(0, str(PROJECT_ROOT / "src"))


def _write_fake_png(path: Path, w: int = 640, h: int = 480):
    """테스트용 더미 PNG 저장."""
    img = np.zeros((h, w, 3), dtype=np.uint8)
    cv2.imwrite(str(path), img)


class TestValidateInputs:
    """validate_inputs 함수 검증 (TC-T22)"""

    def test_returns_required_keys(self, tmp_path):
        """TC-T22-1: 반환 dict에 필수 키 포함"""
        from td3005_input_validator import validate_inputs
        pages_dir = tmp_path / "pages"
        gt_dir = tmp_path / "gt"
        pages_dir.mkdir()
        gt_dir.mkdir()
        _write_fake_png(pages_dir / "p001.png")
        (gt_dir / "p001.txt").write_text("가" * 60, encoding="utf-8")

        result = validate_inputs(pages_dir, gt_dir)
        required = {"total_pages", "valid_pages", "excluded_pages", "validation_passed"}
        assert required.issubset(result.keys())

    def test_valid_page_counted(self, tmp_path):
        """TC-T22-2: 조건 만족 페이지가 valid_pages에 포함"""
        from td3005_input_validator import validate_inputs
        pages_dir = tmp_path / "pages"
        gt_dir = tmp_path / "gt"
        pages_dir.mkdir()
        gt_dir.mkdir()
        _write_fake_png(pages_dir / "p001.png", w=640, h=480)
        (gt_dir / "p001.txt").write_text("가" * 60, encoding="utf-8")

        result = validate_inputs(pages_dir, gt_dir)
        assert result["valid_pages"] == 1
        assert result["total_pages"] == 1

    def test_short_text_excluded(self, tmp_path):
        """TC-T22-3: GT 글자 수 50자 미만 페이지 제외"""
        from td3005_input_validator import validate_inputs
        pages_dir = tmp_path / "pages"
        gt_dir = tmp_path / "gt"
        pages_dir.mkdir()
        gt_dir.mkdir()
        _write_fake_png(pages_dir / "p001.png")
        (gt_dir / "p001.txt").write_text("짧음", encoding="utf-8")  # 2자

        result = validate_inputs(pages_dir, gt_dir)
        assert result["valid_pages"] == 0
        assert len(result["excluded_pages"]) == 1
        assert result["excluded_pages"][0]["reason"] == "text_too_short"

    def test_missing_gt_excluded(self, tmp_path):
        """TC-T22-4: GT 파일 없는 페이지 제외"""
        from td3005_input_validator import validate_inputs
        pages_dir = tmp_path / "pages"
        gt_dir = tmp_path / "gt"
        pages_dir.mkdir()
        gt_dir.mkdir()
        _write_fake_png(pages_dir / "p001.png")
        # GT 파일 없음

        result = validate_inputs(pages_dir, gt_dir)
        assert result["valid_pages"] == 0
        assert any(e["reason"] == "missing_gt" for e in result["excluded_pages"])

    def test_validation_passed_flag(self, tmp_path):
        """TC-T22-5: 유효 페이지 존재 시 validation_passed=True"""
        from td3005_input_validator import validate_inputs
        pages_dir = tmp_path / "pages"
        gt_dir = tmp_path / "gt"
        pages_dir.mkdir()
        gt_dir.mkdir()
        _write_fake_png(pages_dir / "p001.png")
        (gt_dir / "p001.txt").write_text("가" * 60, encoding="utf-8")

        result = validate_inputs(pages_dir, gt_dir)
        assert result["validation_passed"] is True

    def test_all_excluded_flag_false(self, tmp_path):
        """TC-T22-6: 유효 페이지 없으면 validation_passed=False"""
        from td3005_input_validator import validate_inputs
        pages_dir = tmp_path / "pages"
        gt_dir = tmp_path / "gt"
        pages_dir.mkdir()
        gt_dir.mkdir()
        # 이미지 없음

        result = validate_inputs(pages_dir, gt_dir)
        assert result["validation_passed"] is False


class TestSaveReport:
    """save_report 함수 검증"""

    def test_saves_json_file(self, tmp_path):
        """TC-T22-7: save_report가 JSON 파일 생성"""
        from td3005_input_validator import save_report
        data = {"total_pages": 10, "valid_pages": 9,
                 "excluded_pages": [], "validation_passed": True}
        out = save_report(data, tmp_path / "input_validation.json")
        assert out.exists()
        assert out.suffix == ".json"

    def test_saved_json_valid(self, tmp_path):
        """TC-T22-8: 저장된 파일이 유효한 JSON"""
        from td3005_input_validator import save_report
        data = {"total_pages": 5, "valid_pages": 4,
                 "excluded_pages": [{"page": "p003", "reason": "text_too_short"}],
                 "validation_passed": True}
        out = save_report(data, tmp_path / "input_validation.json")
        loaded = json.loads(out.read_text(encoding="utf-8"))
        assert loaded["total_pages"] == 5
