# API

## 원칙

- 계약의 원본은 설계 단계에서 이 문서, 구현 후에는 백엔드가 내보내는 OpenAPI 스펙(`/openapi.json`)이다.
- FE는 OpenAPI 스펙에서 생성한 타입으로만 호출한다.
- 응답은 FastDDD envelope을 따른다. 형식은 `backend/agent/rules/api-response.md`를 본다.
- URL prefix는 context 이름의 단수 kebab-case다(scaffold 기본값).

## 엔드포인트

> 미정: 설계 단계에서 context별로 채운다.
