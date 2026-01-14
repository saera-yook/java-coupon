# 쿠폰 발급 수량 조회 성능 개선 기록

## 배경
`쿠폰의_발급_수량_조회()` 성능 테스트가 평균 100ms 기준을 넘어서 실패했다. 목표는 `/coupons/{id}/issued-count` 호출의 평균 응답 시간을 100ms 이하로 낮추는 것이었다.

## 테스트 구조 이해
테스트는 다음 특성이 있다.

- 10개 스레드가 10초 동안 요청을 반복한다.
- `running` 플래그로 동시 시작을 맞춘다.
- 평균 응답 시간 = 전체 소요 시간 / 전체 요청 수

따라서 단일 쿼리 성능뿐 아니라 동시성, 네트워크, 앱 로직, 커넥션 풀 등의 영향도 함께 반영된다.

## 문제 상황
- 평균 응답 시간이 약 116ms로 기준(<=100ms)을 초과했다.
- `countByCoupon_Id()`가 발생시키는 SQL이 `LEFT JOIN`을 포함한다.
- `member_coupon` 인덱스가 `(used, coupon_id)`로 되어 있어 `coupon_id` 단독 조건에 비효율적이었다.
- 인덱스를 추가해도 기대만큼 성능이 개선되지 않았다.

## 분석 과정

### 1) 쿼리 실행 계획 확인

Hibernate가 실행한 SQL 그대로 `EXPLAIN` / `EXPLAIN ANALYZE`로 확인했다.

- `type=index`가 나오면 인덱스 전체 스캔으로 성능이 낮다.
- `type=ref/range`면 조건에 맞는 인덱스 범위를 탐색한다.
- `ref`는 등가 조건(예: `coupon_id = ?`)에 최적이고, `range`는 범위 조건(예: `BETWEEN`, `>`, `<`, `LIKE 'abc%'`)에 사용된다.

Workbench에서는 도커 포트 매핑 기준으로 접속했다.

- Host: `127.0.0.1`
- Port: `33306`(writer) 또는 `33307`(reader)
- Username/Password: `root` / `root`
- Default Schema: `coupon`

접속 후 Hibernate 로그에 찍힌 SQL에 실제 파라미터 값을 넣어 `EXPLAIN`을 실행했다.

![](./images/explain.png)

### 2) Hibernate 통계 확인
Hibernate 통계를 켜고 JDBC 실행 시간을 로그로 확인했다.

- `application.yml`에 `hibernate.generate_statistics=true` 설정
- `logback-local.xml`에서 `org.hibernate.stat` 로그 레벨을 `DEBUG`로 확인
- 로그에 `nanoseconds spent executing JDBC statements` 같은 문구가 출력된다.

![](./images/hibernate_statistics.png)

### 3) 인덱스 설계 검토
문제가 된 기존 인덱스:

```sql
create index idx_coupon_id on member_coupon (used, coupon_id);
```

`coupon_id`만으로 필터링하는 쿼리에는 선행 컬럼 규칙 때문에 유리하지 않다.

대안 인덱스:

```sql
create index idx_coupon_id on member_coupon (coupon_id, used);
```

`coupon_id` 단독 조건과 `coupon_id + used` 조건 모두 효율적으로 처리할 수 있다.

### 4) 옵티마이저 통계 확인
인덱스를 추가했는데도 평균 시간이 개선되지 않았다.

결론적으로 옵티마이저 통계가 오래되어 잘못된 플랜을 선택한 것으로 판단했고,
`ANALYZE TABLE`로 통계를 갱신했다.

## 해결 방법

### 적용한 조치

1. `(coupon_id, used)` 인덱스 생성
2. 옵티마이저 통계 갱신

```sql
ANALYZE TABLE member_coupon, coupon;
```

### 결과
- 통계 갱신 이후 실행 계획이 개선되었고,
- 평균 응답 시간이 100ms 이하로 내려가면서 테스트가 통과했다.

## 새로 정리한 개념

- `type=index`는 인덱스 전체 스캔, `type=ref/range`는 인덱스 탐색
- 복합 인덱스는 선행 컬럼 순서가 핵심이다.
- 인덱스 변경 후에도 옵티마이저 통계가 갱신되지 않으면 플랜이 바뀌지 않을 수 있다.
- 성능 테스트는 DB 쿼리뿐 아니라 API 전체 경로(네트워크/스레드/풀 대기 포함)를 측정한다.

## 다음에 비슷한 문제가 생길 때의 체크리스트

- 실행 계획 확인 (`EXPLAIN` / `EXPLAIN ANALYZE`)
- 인덱스 선행 컬럼 순서 검토
- 통계 갱신 여부 확인 (`ANALYZE TABLE`)
- 동시성/커넥션 풀 병목 확인
