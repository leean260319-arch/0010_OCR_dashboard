# td3003_preprocessor.md - 소스코드: OCR 입력 전처리

## 문서 정보
- **문서번호**: td3003
- **분류**: 소스코드 (td3000 시리즈)
- **연결 소스**: src/td3003_preprocessor.py
- **작성일**: 2026-02-24

## 문서이력관리

| 버전 | 날짜 | 변경내용 |
|------|------|----------|
| v01 | 2026-02-24 | 초기 생성 |

---

## 모듈 개요

OCR 입력용 이미지 전처리 파이프라인 모듈.

**의존성**: opencv-python, numpy

**전처리 파이프라인**:
1. 그레이스케일 변환
2. 노이즈 제거 (GaussianBlur 3×3)
3. 이진화 (Adaptive Threshold, blockSize=11, C=2)
4. 대비 강화 (CLAHE, clipLimit=2.0)
5. 리사이징 (장변 기준 최대 1280px)

---

## 함수 목록

### preprocess(img) → np.ndarray
- **입력**: BGR 또는 그레이스케일 이미지
- **출력**: 전처리된 그레이스케일 2D ndarray

### save_preprocessed(img, stem, output_dir) → Path
- 전처리 이미지 저장
- 파일명: `{stem}_pre.png`

---

## 관련 테스트

`tests/test_preprocessor.py` - TC-T11~T12 (5/5 PASS)
