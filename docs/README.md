# 설계 문서

제품 차원의 설계 원본. 구현 세부(기능 kickoff, 리팩토링 기록)는 `backend/docs/`에 둔다.

| 문서 | 내용 |
|---|---|
| [product.md](product.md) | 누가, 왜, 어떤 화면을 쓰는가 |
| [domain.md](domain.md) | bounded context 구분과 각 context의 개념 |
| [api.md](api.md) | API 계약 원칙과 엔드포인트 목록 |
| [decisions/](decisions/) | 되돌리기 어려운 결정 기록 (번호순): 0001 모노레포·스택, 0002 브랜치 전략, 0003 PR 흐름·릴리스, 0004 FE 뼈대·라이선스, 0005 FE·BE 역할 |

## 규칙

- 새 기능은 product → domain → api 순서로 문서를 먼저 고친다.
- 결정을 바꿀 때는 기존 결정 문서를 지우지 않고, 새 문서에서 어떤 결정을 대체하는지 적는다.
- 확정되지 않은 내용은 `> 미정:`으로 표시한다.
