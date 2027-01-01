# My Hub

혼자 쓰는 돈 관리와 일정 관리 앱

## 첫 화면
- 오늘 일정과 할 일
- 이번 달 수입, 지출, 잔액 변화
- 다가오는 정기 결제와 납부일

## 개발 원칙
실제 기록은 저장소 밖에 보관하고 개발에는 가상 데이터를 사용한다.

## 구조
- `docs/`: 제품, 도메인, API 설계
- `backend/`: FastAPI + DDD (FastDDD 템플릿 기반)
- `frontend/`: React + Vite + TypeScript (예정)

## 브랜치
`main`(안정) ← `dev`(통합) ← `feature/<작업명>`. 자세한 규칙은 [CLAUDE.md](CLAUDE.md), [결정 0002](docs/decisions/0002-branch-strategy.md).

## 백엔드 실행
```bash
cd backend
uv sync --extra dev
uv run uvicorn main:app --reload
uv run python -m tools.gate   # 0이면 통과
```
