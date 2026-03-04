# td3002_image_augmentor.md - 소스코드: 이미지 오염/변형 세트 생성

## 문서 정보
- **문서번호**: td3002
- **분류**: 소스코드 (td3000 시리즈)
- **연결 소스**: src/td3002_image_augmentor.py
- **작성일**: 2026-02-24

## 문서이력관리

| 버전 | 날짜 | 변경내용 |
|------|------|----------|
| v01 | 2026-02-24 | 초기 생성 |

---

## 모듈 개요

정상/노이즈/왜곡 이미지 세트를 생성하는 모듈. PRD 3.5 기준 파라미터 공식 적용.

**의존성**: opencv-python, numpy

**노이즈 파라미터 공식** (scale 기준):
- sigma = scale × 0.6
- sp_ratio = scale × 0.0004
- spot_r = int(scale × 0.4)
- rotation = scale × 0.2°
- offset = int(scale × 0.6) px
- blur_k = int(scale × 0.18) × 2 + 1

---

## 함수 목록

### save_normal(img, stem, output_dir) → Path
- 원본 이미지를 normal 디렉토리에 저장
- 파일명: `{stem}_normal.png`

### add_noise(img, scale) → np.ndarray
- Gaussian 노이즈 + Salt&Pepper + 얼룩 추가

### generate_noisy_set(img, stem, output_dir, scales=None) → list[Path]
- 5단계 오염 이미지 생성 (scales: [10,30,50,70,90])
- 파일명: `{stem}_noise{scale}.png`

### add_distortion(img, scale) → np.ndarray
- 노이즈 + 회전 + 원근변환 + 모션블러 조합

### generate_distorted_set(img, stem, output_dir, scales=None) → list[Path]
- 5단계 오염+변형 이미지 생성
- 파일명: `{stem}_distort{scale}.png`

---

## 관련 테스트

`tests/test_image_augmentor.py` - TC-T06~T10 (9/9 PASS)
