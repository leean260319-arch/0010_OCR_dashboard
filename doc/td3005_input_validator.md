# td3005_input_validator.md - 소스코드: 레이어1 입력 검증

## 문서 정보
- **문서번호**: td3005
- **분류**: 소스코드 (td3000 시리즈)
- **연결 소스**: src/td3005_input_validator.py
- **작성일**: 2026-02-24

## 문서이력관리

| 버전 | 날짜 | 변경내용 |
|------|------|----------|
| v01 | 2026-02-24 | 초기 생성 |

---

## 모듈 개요

파이프라인 레이어1 입력 검증. 이미지-GT 쌍의 존재, 해상도, 텍스트 길이를 검증.

**의존성**: opencv-python

**검증 항목**:
- GT 파일 존재 여부 (missing_gt)
- GT 글자 수 ≥ 50자 (text_too_short)
- 이미지 최소 해상도 640×480 (resolution_too_low)
- 이미지 파일 손상 여부 (image_corrupt)

---

## 함수 목록

### validate_inputs(pages_dir, gt_dir, min_chars=50, min_width=640, min_height=480) → dict
- **출력**: `{total_pages, valid_pages, excluded_pages, validation_passed}`

### save_report(result, output_path) → Path
- 검증 결과를 JSON 파일로 저장

---

## 관련 테스트

`tests/test_input_validator.py` - TC-T22 (8/8 PASS)
