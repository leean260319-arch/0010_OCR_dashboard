"""
tmp/download_bok_pdf.py - 한국은행 PDF 2종 다운로드
버전: v1.0 | 작성일: 2026-03-03

대상:
  1. 경제전망보고서 2025년 2월 (텍스트 위주)
  2. 금융안정보고서 2024년 12월 (차트 혼합)

실행: .venv/Scripts/python.exe tmp/download_bok_pdf.py
"""
import urllib.request
from pathlib import Path

PROJECT_ROOT = Path(__file__).parent.parent
PDF_DIR = PROJECT_ROOT / "data/02_pdf_source"
PDF_DIR.mkdir(parents=True, exist_ok=True)

TARGETS = [
    {
        "name": "bok_economic_outlook_2025_02.pdf",
        "url": "https://www.bok.or.kr/fileSrc/portal/8758a03a95cd4447ba5efc3c7daea835/1/0f7951f20fe640b6ad4691868b983120.pdf",
        "desc": "경제전망보고서 2025년 2월 (텍스트 위주)",
    },
    {
        "name": "bok_financial_stability_2024_12.pdf",
        "url": "https://www.bok.or.kr/fileSrc/portal/924ccdae7bf6408cb2acb1635a5f423c/1/6afd70f072f147648b4d46a6db78e96f.pdf",
        "desc": "금융안정보고서 2024년 12월 (차트 혼합)",
    },
]


def download_pdf(url: str, dest: Path, desc: str) -> bool:
    if dest.exists():
        size_kb = dest.stat().st_size / 1024
        print(f"  [SKIP] 이미 존재: {dest.name} ({size_kb:.0f} KB)")
        return True

    print(f"  다운로드 중: {desc}")
    print(f"  URL: {url}")
    headers = {
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"
    }
    req = urllib.request.Request(url, headers=headers)
    with urllib.request.urlopen(req, timeout=120) as resp:
        content = resp.read()

    if not content.startswith(b"%PDF"):
        print(f"  경고: PDF 형식 아닐 수 있음 (첫 4바이트: {content[:4]})")

    dest.write_bytes(content)
    print(f"  완료: {dest.name} ({len(content) / 1024:.0f} KB)")
    return True


print("=" * 60)
print("한국은행 PDF 다운로드")
print("=" * 60)

for t in TARGETS:
    dest = PDF_DIR / t["name"]
    print(f"\n[{t['desc']}]")
    download_pdf(t["url"], dest, t["desc"])

print(f"\n저장 위치: {PDF_DIR}")
for p in sorted(PDF_DIR.glob("bok_*.pdf")):
    print(f"  {p.name}  ({p.stat().st_size / 1024:.0f} KB)")
print("완료")
