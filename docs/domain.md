# 도메인

백엔드의 bounded context 구분. context 하나가 `backend/app/contexts/<name>/` 하나가 된다.

> 미정: 아래는 첫 화면에서 뽑은 초안이다. 설계 단계에서 확정한다.

## context 초안

| context | 담당 | 첫 화면 영역 |
|---|---|---|
| schedule | 일정, 할 일 | 오늘 |
| ledger | 수입·지출 기록, 월별 집계 | 이번 달 돈 |
| subscription | 정기 결제, 납부일 계산 | 다가오는 결제 |

## 설계할 때 볼 제약

- FastDDD 규칙상 context끼리 import하지 않는다. 첫 화면처럼 여러 context를 모아 보여주는 경우도 BE가 API 하나로 준다([결정 0005](decisions/0005-fe-be-responsibility.md)). 그 조회 API를 어디에 둘지(별도 조회용 context 등) 정해야 한다.
- 정기 결제가 실제로 나가면 ledger에 지출로 남는가? 남는다면 두 context를 어떻게 잇는지 정해야 한다.
