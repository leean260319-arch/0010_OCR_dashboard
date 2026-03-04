"""
tests/test_pipeline.py - pipeline 모듈 단위 테스트
TC-T36

파이프라인 오케스트레이션 로직 검증 (개별 스텝 함수는 mock으로 격리).
"""
import sys
import pytest
from pathlib import Path
from unittest.mock import patch, MagicMock

PROJECT_ROOT = Path(__file__).parent.parent
sys.path.insert(0, str(PROJECT_ROOT / "src"))

PDF_A = PROJECT_ROOT / "data/02_pdf_source/tax_policy_2025.pdf"


class TestRunDataPrep:
    """run_data_prep 함수 검증 (TC-T36-1~3)"""

    def test_returns_dict_with_required_keys(self, tmp_path):
        """TC-T36-1: run_data_prep이 필수 키를 가진 dict 반환"""
        from td3008_pipeline import run_data_prep
        with patch("td3008_pipeline.split_pdf_to_images", return_value=[tmp_path / "p001.png"]) as mock_split, \
             patch("td3008_pipeline.extract_text_per_page", return_value={0: "텍스트"}) as mock_text, \
             patch("td3008_pipeline.save_normal", return_value=tmp_path / "normal.png") as mock_normal, \
             patch("td3008_pipeline.generate_noisy_set", return_value=[]) as mock_noisy, \
             patch("td3008_pipeline.generate_distorted_set", return_value=[]) as mock_dist:
            result = run_data_prep(PDF_A, tmp_path)
        assert isinstance(result, dict)
        assert "page_images" in result
        assert "gt_texts" in result

    def test_calls_split_pdf(self, tmp_path):
        """TC-T36-2: PDF 분할 함수 호출"""
        from td3008_pipeline import run_data_prep
        with patch("td3008_pipeline.split_pdf_to_images", return_value=[]) as mock_split, \
             patch("td3008_pipeline.extract_text_per_page", return_value={}) as mock_text, \
             patch("td3008_pipeline.save_normal", return_value=None), \
             patch("td3008_pipeline.generate_noisy_set", return_value=[]), \
             patch("td3008_pipeline.generate_distorted_set", return_value=[]):
            run_data_prep(PDF_A, tmp_path)
        mock_split.assert_called_once()

    def test_calls_image_augmentation(self, tmp_path):
        """TC-T36-3: 이미지 증강 함수 호출"""
        from td3008_pipeline import run_data_prep
        # pdf_splitter가 1개 이미지를 반환하면 augmentation 호출 여부 확인
        fake_img_path = tmp_path / "p001.png"
        import numpy as np
        import cv2
        cv2.imwrite(str(fake_img_path), np.zeros((100, 100, 3), dtype=np.uint8))

        with patch("td3008_pipeline.split_pdf_to_images", return_value=[fake_img_path]), \
             patch("td3008_pipeline.extract_text_per_page", return_value={0: "텍스트"}), \
             patch("td3008_pipeline.save_normal", return_value=fake_img_path) as mock_normal, \
             patch("td3008_pipeline.generate_noisy_set", return_value=[]) as mock_noisy, \
             patch("td3008_pipeline.generate_distorted_set", return_value=[]) as mock_dist:
            run_data_prep(PDF_A, tmp_path)
        mock_noisy.assert_called()
        mock_dist.assert_called()


class TestRunValidation:
    """run_validation 함수 검증 (TC-T36-4)"""

    def test_saves_input_validation_json(self, tmp_path):
        """TC-T36-4: input_validation.json 파일 생성"""
        from td3008_pipeline import run_validation
        pages_dir = tmp_path / "pages"
        gt_dir = tmp_path / "gt"
        pages_dir.mkdir()
        gt_dir.mkdir()

        mock_result = {"total_pages": 5, "valid_pages": 5,
                       "excluded_pages": [], "validation_passed": True}
        with patch("td3008_pipeline.validate_inputs", return_value=mock_result), \
             patch("td3008_pipeline.save_report", return_value=tmp_path / "input_validation.json") as mock_save:
            run_validation(pages_dir, gt_dir, tmp_path)
        mock_save.assert_called_once()


class TestRunReports:
    """run_reports 함수 검증 (TC-T36-5)"""

    def test_calls_report_functions(self, tmp_path):
        """TC-T36-5: 리포트 생성 함수 호출"""
        from td3008_pipeline import run_reports
        with patch("td3008_pipeline.generate_comparison_report",
                   return_value=(tmp_path / "report.csv", tmp_path / "report.json")) as mock_cr, \
             patch("td3008_pipeline.generate_version_reports", return_value=[]) as mock_vr, \
             patch("td3008_pipeline.plot_cer_comparison", return_value=tmp_path / "cer.png") as mock_pc, \
             patch("td3008_pipeline.plot_degradation_curve", return_value=tmp_path / "deg.png") as mock_pd:
            run_reports({}, {}, {}, {}, {}, tmp_path)
        mock_cr.assert_called_once()
        mock_pc.assert_called_once()
        mock_pd.assert_called_once()
