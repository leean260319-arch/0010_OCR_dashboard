"""
OCR 테스트 페이지
단일 이미지로 4종 OCR 라이브러리 비교 테스트
"""

import streamlit as st
import time
from pathlib import Path

import cv2
import numpy as np
import pandas as pd
from PIL import Image

st.set_page_config(page_title="OCR 테스트", page_icon="🖼️")

st.title("🖼️ OCR 테스트")
st.markdown("이미지를 업로드하여 4종 OCR 라이브러리 비교 테스트")

with st.sidebar:
    st.header("⚙️ 설정")

    preprocess_option = st.selectbox(
        "전처리 방법",
        ["standard", "grayscale", "clahe", "otsu", "none"],
        format_func=lambda x: {
            "standard": "표준 (Gray+Blur+AdaptThresh+CLAHE)",
            "grayscale": "그레이스케일만",
            "clahe": "그레이스케일+CLAHE",
            "otsu": "Otsu 이진화",
            "none": "없음 (원본 그대로)",
        }[x],
        help="OCR 전 이미지 전처리 방법 선택",
    )

    selected_libs = st.multiselect(
        "사용할 OCR 라이브러리",
        ["PaddleOCR", "EasyOCR", "Tesseract", "DocTR"],
        default=["PaddleOCR", "EasyOCR", "Tesseract", "DocTR"],
    )

    confidence_threshold = st.slider("신뢰도 임계값", 0.0, 1.0, 0.3, 0.05)

uploaded_file = st.file_uploader(
    "이미지 파일 선택 (JPG, PNG)", type=["jpg", "jpeg", "png"]
)

if uploaded_file:
    col1, col2 = st.columns([1, 1])

    with col1:
        st.subheader("📤 업로드 이미지")
        image = Image.open(uploaded_file)
        st.image(image, use_container_width=True)

        img_array = np.array(image)
        if img_array.ndim == 2:
            img_bgr = cv2.cvtColor(img_array, cv2.COLOR_GRAY2BGR)
        elif img_array.shape[2] == 4:
            img_bgr = cv2.cvtColor(img_array, cv2.COLOR_RGBA2BGR)
        else:
            img_bgr = cv2.cvtColor(img_array, cv2.COLOR_RGB2BGR)

    with col2:
        st.subheader("⚙️ 전처리 결과")
        if preprocess_option != "none":
            try:
                from src.td3003_preprocessor import preprocess_method

                preprocessed = preprocess_method(img_bgr, preprocess_option)
                display = (
                    preprocessed
                    if preprocessed.ndim == 3
                    else cv2.cvtColor(preprocessed, cv2.COLOR_GRAY2RGB)
                )
                st.image(display, caption=f"전처리: {preprocess_option}", use_container_width=True)
            except Exception as e:
                st.warning(f"전처리 오류: {e}")
                preprocessed = img_bgr
        else:
            st.info("전처리 없음 (원본 사용)")
            preprocessed = img_bgr

    if st.button("🚀 OCR 실행", type="primary"):
        results_container = st.container()

        with results_container:
            st.markdown("### 📊 OCR 결과")

            results = {}

            if "PaddleOCR" in selected_libs:
                with st.spinner("PaddleOCR 실행 중..."):
                    try:
                        from src.td3004_multi_ocr_runner import paddle_ocr

                        start = time.time()
                        paddle_results = paddle_ocr(preprocessed)
                        elapsed = time.time() - start
                        results["PaddleOCR"] = {"data": paddle_results, "time": elapsed}
                        st.success(f"PaddleOCR 완료 ({elapsed:.2f}초)")
                    except ImportError:
                        st.info(
                            "PaddleOCR는 Python 버전 호환 문제로 실행되지 않습니다. "
                            "(.venv_paddle 환경에서만 실행 가능)"
                        )
                    except Exception as e:
                        st.error(f"PaddleOCR 오류: {e}")

            if "EasyOCR" in selected_libs:
                with st.spinner("EasyOCR 실행 중..."):
                    try:
                        from src.td3004_multi_ocr_runner import easy_ocr

                        start = time.time()
                        easy_results = easy_ocr(preprocessed)
                        elapsed = time.time() - start
                        results["EasyOCR"] = {"data": easy_results, "time": elapsed}
                        st.success(f"EasyOCR 완료 ({elapsed:.2f}초)")
                    except Exception as e:
                        st.error(f"EasyOCR 오류: {e}")

            if "Tesseract" in selected_libs:
                with st.spinner("Tesseract 실행 중..."):
                    try:
                        from src.td3004_multi_ocr_runner import tesseract_ocr

                        start = time.time()
                        tesseract_results = tesseract_ocr(preprocessed)
                        elapsed = time.time() - start
                        results["Tesseract"] = {
                            "data": tesseract_results,
                            "time": elapsed,
                        }
                        st.success(f"Tesseract 완료 ({elapsed:.2f}초)")
                    except Exception as e:
                        st.error(f"Tesseract 오류: {e}")

            if "DocTR" in selected_libs:
                with st.spinner("DocTR 실행 중..."):
                    try:
                        from src.td3004_multi_ocr_runner import doctr_ocr

                        start = time.time()
                        doctr_results = doctr_ocr(preprocessed)
                        elapsed = time.time() - start
                        results["DocTR"] = {"data": doctr_results, "time": elapsed}
                        st.success(f"DocTR 완료 ({elapsed:.2f}초)")
                    except Exception as e:
                        st.error(f"DocTR 오류: {e}")

            st.markdown("---")

            tab1, tab2, tab3 = st.tabs(
                ["📝 텍스트 결과", "📈 성능 비교", "🔍 상세 정보"]
            )

            with tab1:
                for lib_name, result in results.items():
                    filtered = [
                        r
                        for r in result["data"]
                        if r["confidence"] >= confidence_threshold
                    ]
                    with st.expander(f"{lib_name} ({len(filtered)}개 텍스트)"):
                        for i, r in enumerate(filtered):
                            st.text_area(
                                f"텍스트 {i + 1}",
                                value=r["text"],
                                height=50,
                                key=f"{lib_name}_text_{i}",
                            )
                            st.caption(f"신뢰도: {r['confidence']:.2%}")

                st.markdown("---")
                st.caption(f"신뢰도 임계값별 인식 텍스트 수 (현재 적용: {confidence_threshold:.2f})")
                threshold_rows = []
                for t in [0.1, 0.2, 0.3, 0.4, 0.5, 0.6, 0.7]:
                    marker = " ◀" if abs(t - confidence_threshold) < 0.06 else ""
                    row = {"임계값": f"{t:.1f}{marker}"}
                    for lib_name, result in results.items():
                        row[lib_name] = sum(1 for r in result["data"] if r["confidence"] >= t)
                    threshold_rows.append(row)
                st.dataframe(
                    pd.DataFrame(threshold_rows).set_index("임계값"),
                    use_container_width=True,
                )

            with tab2:
                if results:
                    comp_data = []
                    for lib_name, result in results.items():
                        texts = [
                            r["text"]
                            for r in result["data"]
                            if r["confidence"] >= confidence_threshold
                        ]
                        avg_conf = (
                            np.mean(
                                [
                                    r["confidence"]
                                    for r in result["data"]
                                    if r["confidence"] >= confidence_threshold
                                ]
                            )
                            if texts
                            else 0
                        )
                        comp_data.append(
                            {
                                "라이브러리": lib_name,
                                "인식 텍스트 수": len(texts),
                                "평균 신뢰도": f"{avg_conf:.2%}",
                                "처리 시간(초)": f"{result['time']:.2f}",
                            }
                        )

                    df = pd.DataFrame(comp_data)
                    st.dataframe(df, use_container_width=True)

                    st.bar_chart(
                        pd.DataFrame(
                            {
                                "라이브러리": [d["라이브러리"] for d in comp_data],
                                "인식 수": [d["인식 텍스트 수"] for d in comp_data],
                            }
                        ).set_index("라이브러리")
                    )

            with tab3:
                for lib_name, result in results.items():
                    filtered = [
                        r
                        for r in result["data"]
                        if r["confidence"] >= confidence_threshold
                    ]
                    with st.expander(f"{lib_name} JSON"):
                        import json

                        st.code(
                            json.dumps(filtered, ensure_ascii=False, indent=2),
                            language="json",
                        )

else:
    st.info("👆 이미지를 업로드하여 OCR 테스트를 시작하세요.")

    st.markdown("### 📋 테스트 방법")
    st.markdown("""
    1. 이미지 파일(JPG, PNG)을 업로드
    2. 사이드바에서 OCR 라이브러리 선택
    3. 'OCR 실행' 버튼 클릭
    4. 결과 비교 분석
    """)
