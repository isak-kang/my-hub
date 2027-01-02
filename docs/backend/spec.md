# 백엔드 명세

백엔드의 bounded context 구분. context 하나가 `backend/app/contexts/<name>/` 하나가 된다.

> 미정: 아래는 첫 화면에서 뽑은 초안이다. 설계 단계에서 확정한다.

## context 초안

| context | 담당 | 기능 순서 |
|---|---|---|
| identity | 사용자, 허용 이메일, 세션, 구글 로그인 ([결정 0006](../decisions/0006-auth-google-oauth-session.md)) | 먼저 |
| schedule | 일정, 할 일 | 1 |
| ledger | 수입·지출 기록, 분류, 월별 집계, 거래내역 파일 가져오기 | 2 |
| subscription | 정기 결제, 납부일 계산 | 2 |
| goal | 목표, 진행률 | 3 |
| portfolio | 토스증권 연동(조회 전용), 보유 종목, 평가액 | 4 |

## 설계할 때 볼 제약

- FastDDD 규칙상 context끼리 import하지 않는다. 첫 화면처럼 여러 context를 모아 보여주는 경우도 BE가 API 하나로 준다([결정 0005](../decisions/0005-fe-be-responsibility.md)). 그 조회 API를 어디에 둘지(별도 조회용 context 등) 정해야 한다.
- 정기 결제는 납부일에 ledger에 지출로 자동 기록된다(기획서 4장). context끼리 import하지 않으므로, subscription과 ledger를 어떻게 잇는지(예약 작업, 이벤트 등) 정해야 한다. 같은 결제를 두 번 기록하지 않아야 하고, 서버가 꺼져 있던 날도 나중에 따라잡아야 한다.
- 모든 context의 데이터는 `user_id`로 사용자에게 묶인다. 모든 조회와 변경은 로그인한 사용자의 데이터만 다루고, 이것을 시험으로 확인한다.
- portfolio는 토스증권의 주문 API를 부르는 코드를 두지 않는다. 사용자별 API 키는 암호화해서 저장한다.
