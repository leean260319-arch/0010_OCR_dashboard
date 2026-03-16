"""
OCR 모델 비교 테스트 - 메인 앱
Streamlit Multi-OCR Comparison App

4종 OCR 라이브러리 비교: PaddleOCR, EasyOCR, Tesseract, DocTR
"""

import streamlit as st
from pathlib import Path

st.set_page_config(
    page_title="OCR 모델 비교",
    page_icon="📝",
    layout="wide",
    initial_sidebar_state="expanded",
)

st.title("📝 OCR 모델 비교 테스트")
st.markdown("### 4종 OCR 라이브러리 성능 비교")

col1, col2, col3, col4 = st.columns(4)

with col1:
    st.metric("PaddleOCR", "지원", "百度 AI")

with col2:
    st.metric("EasyOCR", "지원", "CRAFT+CRNN")

with col3:
    st.metric("Tesseract", "지원", "LSTM 기반")

with col4:
    st.metric("DocTR", "지원", "TensorFlow/PyTorch")

st.markdown("---")

st.markdown("""
## 🎯 시작하기

좌측 사이드바에서 페이지를 선택하세요:

| 페이지 | 설명 |
|--------|------|
| **OCR 테스트** | 단일 이미지로 4종 OCR 라이브러리 비교 |
| **배치 테스트** | 여러 이미지 일괄 처리 |
| **결과 분석** | 정확도/속도 비교 차트 |
""")

st.markdown("---")

with st.expander("📋 프로젝트 정보"):
    st.markdown("""
    - **프로젝트**: OCR 라이브러리 성능 비교 테스트
    - **대상**: PaddleOCR, EasyOCR, Tesseract OCR, DocTR
    - **목적**: 이미지 조건별 OCR 정확도 및 처리 속도 비교
    - **참고**: `doc/d0001_prd.md` 참조
    """)
