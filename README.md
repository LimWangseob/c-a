# coupang-analytics

쿠팡 셀러 운영 자동화 데스크톱 도구. 관리 계정들의 **상품별 × 일자별** 지표를 수집해
"상품별 노출 및 판매 현황" 워크북을 생성한다. 구조 설명은 [designs/DESIGN.md](designs/DESIGN.md), 규칙은 현행판 [docs/CURRENT_RULES.md](docs/CURRENT_RULES.md).

## 수집 지표

| 지표 | 정의 | 출처 |
|---|---|---|
| 노출순위 | 비로그인 검색 시 광고 제외 오가닉 순위 | 쿠팡 검색 (Q2) |
| 노출건수 | 판매분석 `조회` | 쿠팡 윙 판매분석 (Q1) |
| 판매건수 | 판매분석 `판매량` | 쿠팡 윙 판매분석 (Q1) |
| 방문자건수 | 판매분석 `방문자` | 쿠팡 윙 판매분석 (Q1) |

## 더 보기

- 실행·문서 지도·게이트 = [CLAUDE.md](CLAUDE.md) · 규칙 요약 = [docs/START.md](docs/START.md)
- 앱 구조·환경 = [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md) · 설치·배포 = [INSTALL.md](INSTALL.md)(Windows 전용 · 실제 Google Chrome 필요)
