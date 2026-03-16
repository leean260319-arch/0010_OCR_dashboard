"""
배치 테스트 페이지
여러 이미지 일괄 처리
"""

import streamlit as st
import time
from pathlib import Path

import cv2
import numpy as np
from PIL import Image

st.set_page_config(page_title="배치 테스트", page_icon="📁")

st.title("📁 배치 테스트")
st.markdown("여러 이미지를 일괄로 처리하여 OCR 성능 비교")

with st.sidebar:
    st.header("⚙️ 배치 설정")

    selected_libs = st.multiselect(
        "사용할 OCR 라이브러리",
        ["PaddleOCR", "EasyOCR", "Tesseract", "DocTR"],
        default=["PaddleOCR", "EasyOCR", "Tesseract"],
    )

    use_preprocess = st.checkbox("전처리 사용", value=True)

uploaded_files = st.file_uploader(
    "이미지 파일들 선택 (여러 개 가능)",
    type=["jpg", "jpeg", "png"],
    accept_multiple_files=True,
)

if uploaded_files:
    st.info(f"📂 {len(uploaded_files)}개 파일 선택됨")

    if st.button("🚀 배치 OCR 실행", type="primary"):
        progress_bar = st.progress(0)
        status_text = st.empty()

        all_results = {}

        for i, uploaded_file in enumerate(uploaded_files):
            status_text.text(
                f"처리 중: {uploaded_file.name} ({i + 1}/{len(uploaded_files)})"
            )
            progress_bar.progress((i + 1) / len(uploaded_files))

            image = Image.open(uploaded_file)
            img_array = np.array(image)

            if img_array.ndim == 2:
                img_bgr = cv2.cvtColor(img_array, cv2.COLOR_GRAY2BGR)
            elif img_array.shape[2] == 4:
                img_bgr = cv2.cvtColor(img_array, cv2.COLOR_RGBA2BGR)
            else:
                img_bgr = cv2.cvtColor(img_array, cv2.COLOR_RGB2BGR)

            if use_preprocess:
                try:
                    from src.td3003_preprocessor import preprocess

                    img_processed = preprocess(img_bgr)
                except Exception:
                    img_processed = img_bgr
            else:
                img_processed = img_bgr

            file_results = {}

            if "PaddleOCR" in selected_libs:
                try:
                    from src.td3004_multi_ocr_runner import paddle_ocr

                    start = time.time()
                    result = paddle_ocr(img_processed)
                    file_results["PaddleOCR"] = {
                        "count": len(result),
                        "time": time.time() - start,
                    }
                except Exception as e:
                    file_results["PaddleOCR"] = {"error": str(e)}

            if "EasyOCR" in selected_libs:
                try:
                    from src.td3004_multi_ocr_runner import easy_ocr

                    start = time.time()
                    result = easy_ocr(img_processed)
                    file_results["EasyOCR"] = {
                        "count": len(result),
                        "time": time.time() - start,
                    }
                except Exception as e:
                    file_results["EasyOCR"] = {"error": str(e)}

            if "Tesseract" in selected_libs:
                try:
                    from src.td3004_multi_ocr_runner import tesseract_ocr

                    start = time.time()
                    result = tesseract_ocr(img_processed)
                    file_results["Tesseract"] = {
                        "count": len(result),
                        "time": time.time() - start,
                    }
                except Exception as e:
                    file_results["Tesseract"] = {"error": str(e)}

            if "DocTR" in selected_libs:
                try:
                    from src.td3004_multi_ocr_runner import doctr_ocr

                    start = time.time()
                    result = doctr_ocr(img_processed)
                    file_results["DocTR"] = {
                        "count": len(result),
                        "time": time.time() - start,
                    }
                except Exception as e:
                    file_results["DocTR"] = {"error": str(e)}

            all_results[uploaded_file.name] = file_results

        status_text.text("✅ 배치 처리 완료!")
        progress_bar.progress(100)

        st.markdown("---")
        st.subheader("📊 배치 결과")

        import pandas as pd

        rows = []
        for filename, lib_results in all_results.items():
            for lib_name, result in lib_results.items():
                if "error" not in result:
                    rows.append(
                        {
                            "파일명": filename,
                            "라이브러리": lib_name,
                            "인식 수": result.get("count", 0),
                            "처리 시간(초)": result.get("time", 0),
                        }
                    )

        if rows:
            df = pd.DataFrame(rows)
            st.dataframe(df, use_container_width=True)

            st.markdown("### 📈 라이브러리별 평균")
            summary = (
                df.groupby("라이브러리")
                .agg({"인식 수": "mean", "처리 시간(초)": "mean"})
                .round(2)
            )
            st.dataframe(summary, use_container_width=True)
        else:
            st.warning("결과 데이터가 없습니다.")

else:
    st.info("👆 이미지를 여러 개 업로드하여 배치 테스트를 시작하세요.")
