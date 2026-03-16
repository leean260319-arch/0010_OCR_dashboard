"""
결과 분석 페이지
OCR 결과 비교 차트 및 분석
"""

import streamlit as st
import json
from pathlib import Path

import pandas as pd

st.set_page_config(page_title="결과 분석", page_icon="📊")

st.title("📊 결과 분석")
st.markdown("OCR 테스트 결과 비교 및 시각화")

st.sidebar.header("📂 데이터 로드")

data_dir = st.sidebar.text_input("결과 디렉토리", value="data/output/ocr_results")

load_button = st.sidebar.button("결과 로드")

if load_button:
    results_by_lib = {"PaddleOCR": [], "EasyOCR": [], "Tesseract": [], "DocTR": []}

    lib_dirs = {
        "PaddleOCR": "paddle",
        "EasyOCR": "easy",
        "Tesseract": "tesseract",
        "DocTR": "doctr",
    }

    for lib_name, lib_dir in lib_dirs.items():
        result_path = Path(data_dir) / lib_dir
        if result_path.exists():
            for json_file in result_path.glob("*.json"):
                try:
                    with open(json_file, "r", encoding="utf-8") as f:
                        data = json.load(f)
                    results_by_lib[lib_name].append(
                        {
                            "filename": json_file.stem,
                            "text_count": len(data),
                            "avg_confidence": sum(d.get("confidence", 0) for d in data)
                            / len(data)
                            if data
                            else 0,
                            "results": data,
                        }
                    )
                except Exception as e:
                    st.warning(f"{json_file.name} 로드 오류: {e}")

    for lib_name, results in results_by_lib.items():
        st.markdown(f"### {lib_name}: {len(results)}개 파일")

    tab1, tab2, tab3 = st.tabs(["📈 성능 비교", "📝 텍스트 분석", "📋 상세 데이터"])

    with tab1:
        st.subheader("라이브러리별 성능 비교")

        comp_data = []
        for lib_name, results in results_by_lib.items():
            if results:
                total_texts = sum(r["text_count"] for r in results)
                avg_conf = sum(r["avg_confidence"] for r in results) / len(results)
                comp_data.append(
                    {
                        "라이브러리": lib_name,
                        "총 파일 수": len(results),
                        "총 인식 텍스트": total_texts,
                        "평균 신뢰도": f"{avg_conf:.2%}",
                    }
                )

        if comp_data:
            df = pd.DataFrame(comp_data)
            st.dataframe(df, use_container_width=True)

            col1, col2 = st.columns(2)
            with col1:
                st.bar_chart(
                    pd.DataFrame(
                        {
                            "라이브러리": [d["라이브러리"] for d in comp_data],
                            "총 인식 텍스트": [d["총 인식 텍스트"] for d in comp_data],
                        }
                    ).set_index("라이브러리")
                )
            with col2:
                conf_data = {
                    d["라이브러리"]: float(d["평균 신뢰도"].replace("%", "")) / 100
                    for d in comp_data
                }
                st.bar_chart(pd.DataFrame(conf_data, index=["평균 신뢰도"]).T)
        else:
            st.info("결과 데이터가 없습니다. 먼저 OCR 테스트를 실행하세요.")

    with tab2:
        st.subheader("텍스트 인식 결과")

        selected_lib = st.selectbox("라이브러리 선택", list(results_by_lib.keys()))

        if results_by_lib[selected_lib]:
            selected_file = st.selectbox(
                "파일 선택", [r["filename"] for r in results_by_lib[selected_lib]]
            )

            file_data = next(
                (
                    r
                    for r in results_by_lib[selected_lib]
                    if r["filename"] == selected_file
                ),
                None,
            )

            if file_data:
                st.markdown(f"**인식 텍스트 수:** {file_data['text_count']}")
                st.markdown(f"**평균 신뢰도:** {file_data['avg_confidence']:.2%}")

                for i, item in enumerate(file_data["results"]):
                    with st.expander(f"텍스트 {i + 1}"):
                        st.text_area(
                            "내용",
                            value=item.get("text", ""),
                            height=60,
                            key=f"text_{selected_lib}_{selected_file}_{i}",
                        )
                        st.caption(f"신뢰도: {item.get('confidence', 0):.2%}")
        else:
            st.info("데이터가 없습니다.")

    with tab3:
        st.subheader("상세 데이터 테이블")

        all_rows = []
        for lib_name, results in results_by_lib.items():
            for r in results:
                for item in r["results"]:
                    all_rows.append(
                        {
                            "라이브러리": lib_name,
                            "파일": r["filename"],
                            "텍스트": item.get("text", ""),
                            "신뢰도": item.get("confidence", 0),
                        }
                    )

        if all_rows:
            df_all = pd.DataFrame(all_rows)
            st.dataframe(df_all, use_container_width=True)

            csv = df_all.to_csv(index=False).encode("utf-8")
            st.download_button(
                "📥 CSV 다운로드",
                csv,
                "ocr_results.csv",
                "text/csv",
                key="download-csv",
            )
        else:
            st.info("데이터가 없습니다.")

else:
    st.info("👈 사이드바에서 '결과 로드' 버튼을 클릭하여 분석할 데이터를 선택하세요.")

    st.markdown("### 📋 사용 방법")
    st.markdown("""
    1. 결과 디렉토리 경로 설정 (기본: `data/output/ocr_results`)
    2. '결과 로드' 버튼 클릭
    3. 탭을 전환하여 다양한 분석 보기
       - **성능 비교**: 라이브러리별 인식 수, 신뢰도 비교
       - **텍스트 분석**: 개별 파일별 인식 결과 확인
       - **상세 데이터**: 전체 데이터를 테이블로 보기 및 CSV 다운로드
    """)
