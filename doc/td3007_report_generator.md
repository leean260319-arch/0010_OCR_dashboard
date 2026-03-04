# td3007_report_generator.md - 소스코드: 리포트 및 시각화 생성

## 문서 정보
- **문서번호**: td3007
- **분류**: 소스코드 (td3000 시리즈)
- **연결 소스**: src/td3007_report_generator.py
- **작성일**: 2026-02-24

## 문서이력관리

| 버전 | 날짜 | 변경내용 |
|------|------|----------|
| v01 | 2026-02-24 | 초기 생성 |

---

## 모듈 개요

라이브러리 × 조건 × 단계 비교 리포트 및 matplotlib 차트를 생성하는 모듈.

**의존성**: pandas, matplotlib (Agg 백엔드)

---

## 함수 목록

### generate_comparison_report(cer_data, perf_data, output_dir) → (Path, Path)
- 비교 리포트 CSV + JSON 생성
- 출력: `comparison_report.csv`, `comparison_report.json`

### generate_version_reports(v1_cer, v2_cer, v3_cer, output_dir) → list[Path]
- 버전별(v1.0/v2.0/v3.0) CSV 3개 생성

### plot_cer_comparison(cer_data, output_path) → Path
- 라이브러리별 평균 CER 막대 차트

### plot_degradation_curve(cer_by_stage, output_path) → Path
- 노이즈 단계별 CER 성능 저하 선 그래프 + 50% 기준선

---

## 관련 테스트

`tests/test_report_generator.py` - TC-T32~T35 (8/8 PASS)
