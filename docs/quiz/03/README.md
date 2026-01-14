# 현재_발급_가능한_쿠폰_조회 성능 개선 기록

## 배경
- 목표: `현재_발급_가능한_쿠폰_조회()` 응답 시간을 줄이고, 느려지는 원인을 데이터로 확인한다.
- 테스트 기준: 통과 기준은 평균 500ms 이하였는데, 실제 측정은 약 20ms로 이미 충분히 빠른 상태였다. 그래서 **테스트가 정상적으로 계획·수행된 것이 맞는지** 확인하려고 버퍼풀/디스크 읽기 등 다양한 관찰 지표를 먼저 점검했다.
- 환경: Docker로 MySQL writer/reader 컨테이너를 띄운 구조였지만, 애플리케이션은 `spring.datasource` 단일 설정으로 **writer(33306)** 에만 연결되어 있었다.

## 문제 확인 과정
### 1) DB 라우팅 확인: 실제로 어디에 붙는지부터 본다
애플리케이션이 reader로 붙는 줄 알았지만, 설정을 보면 단일 DataSource만 사용 중이었다.
- `src/main/resources/application.yml`의 `spring.datasource.jdbc-url`이 `localhost:33306`로 고정
- 라우팅 DataSource나 read/write 분기 로직이 없음

즉, **조회도 writer로만 수행**되는 상태였다.

![](./images/jdbc_url.png)

### 2) 버퍼풀/디스크 읽기 확인: "디스크를 읽고 있는지" 판단한다
InnoDB에는 버퍼풀이 있고, 디스크를 읽지 않아도 캐시(버퍼풀)로 처리되는 경우가 많다.
다음 두 값을 비교하면 된다.

- `Innodb_buffer_pool_reads`: 디스크에서 실제로 읽은 횟수
- `Innodb_buffer_pool_read_requests`: 버퍼풀에 페이지를 요청한 횟수(캐시 히트 포함)

```sql
FLUSH STATUS;
SHOW GLOBAL STATUS LIKE 'Innodb_buffer_pool_reads';
SHOW GLOBAL STATUS LIKE 'Innodb_buffer_pool_read_requests';
```

컨테이너 재시작 직후에도 값이 존재했다. 이유는 InnoDB가 부팅하면서 내부 메타데이터를 읽기 때문이다.
또한 `FLUSH STATUS`로 모든 값이 0이 되지 않는 카운터가 있어, **전/후 차이를 직접 비교**하는 방식이 안전하다.

```sql
테스트 실행 전/후 차이 비교
'Innodb_buffer_pool_reads': 987 -> 1011
'Innodb_buffer_pool_read_requests': 18759 -> 57828967
```
디스크 읽기는 +24로 소량 증가했고, 대부분의 요청은 버퍼풀에서 처리된 것을 확인했다.
이는 **쿼리가 많은 페이지를 요청하긴 했지만, 실제 디스크 I/O는 거의 발생하지 않았다는 의미**다. 즉, 성능 병목은 디스크보다는 **인덱스 부재로 인한 과도한 스캔량**에 더 가깝다고 판단할 수 있다.

### 3) performance_schema로 "어떤 쿼리"가 비용을 쓰는지 확인
쿼리별 누적 통계를 보면, 문제가 되는 쿼리를 특정할 수 있다.

```sql
SELECT
  DIGEST_TEXT,
  COUNT_STAR,
  SUM_TIMER_WAIT/1000000000000 AS total_sec,
  SUM_ROWS_EXAMINED
FROM performance_schema.events_statements_summary_by_digest
WHERE DIGEST_TEXT LIKE '%coupon%'
  AND DIGEST_TEXT LIKE '%issuable%'
ORDER BY SUM_TIMER_WAIT DESC;
```

여기서 `SUM_ROWS_EXAMINED`가 크다는 것은 **많은 행을 훑고 있다는 뜻**이다.
`EXPLAIN` 결과도 **풀테이블 스캔**으로 나왔다.

- `events_statements_summary_by_digest` 결과 화면 캡처
![](./images/query_statistics.png)
- `EXPLAIN` 결과 캡처 (type=ALL, rows 큰 값)
![](./images/explain_before.png)

## 원인
쿼리 조건은 다음과 같다.

```sql
WHERE
  issuable = ?
  AND coupon_status = ?
  AND issue_started_at < ?
  AND issue_ended_at > ?
```

하지만 인덱스는 **PK와 `coupon_status` 단일 인덱스만 존재**했다.
`issuable`(2)와 `coupon_status`(3)는 카디널리티가 매우 낮아 선택도가 낮다.
즉, 인덱스를 타더라도 필터링 효과가 거의 없고, **시간 조건을 위한 인덱스가 없어 풀테이블 스캔**이 발생했다.

- `SHOW INDEX FROM coupon` 결과 캡처
![](./images/cardinality.png)
## 해결
### 인덱스 설계 방향
시간이 지날수록 `issue_started_at < now`는 통과하는 행이 늘고,
`issue_ended_at > now`는 통과하는 행이 줄어든다.
따라서 보통은 **`issue_ended_at`이 더 선택적**이라 판단하고 선두 컬럼으로 사용했다.

### 최종 적용 인덱스
```sql
CREATE INDEX idx_coupon_issue_time
  ON coupon (issue_ended_at, issue_started_at);
```
- 인덱스 적용 후 `EXPLAIN` 결과
![](./images/explain_after.png)

### 결과
- `현재_발급_가능한_쿠폰_조회()` 평균 응답 시간이 **약 20ms → 0ms 수준으로 개선**.

## 부가 이슈: 클라이언트 포트 고갈
- 성능 개선 후 부하 테스트에서 다음 오류 발생:
  - `java.net.BindException: Can't assign requested address`
- 원인:
  - 테스트 클라이언트(RestAssured)가 과도하게 빠르게 요청을 생성하면서 로컬 포트가 고갈됨.
- 운영에서는 일반 사용자 클라이언트에서 흔하지 않으나, **부하 테스트에서는 발생 가능**.
- 테스트 오류 로그 캡처
![](./images/bind_exception.png)

## 배운 점
- **read/write 분기 로직이 없으면 reader는 전혀 사용되지 않는다.**
- `Innodb_buffer_pool_reads`는 디스크 읽기, `Innodb_buffer_pool_read_requests`는 버퍼풀 요청이며 둘의 차이로 캐시 히트율을 판단한다.
- `FLUSH STATUS`는 모든 InnoDB 카운터를 0으로 만들지 않는다. **전/후 차이 계산이 안전하다.**
- 카디널리티가 낮은 컬럼은 인덱스 선두에 두는 것이 항상 유리하지 않다.
- **범위 조건을 포함한 복합 인덱스 설계**가 풀스캔을 줄이는 핵심이다.

## 다음 후보 개선
- `issuable`/`coupon_status`의 분포와 실제 필터링 효과를 수치로 확인한 뒤 인덱스 조정 검토.
- 더 현실적인 부하 테스트를 위해 클라이언트 커넥션 풀/keep-alive 설정 또는 분산 부하 도구 사용.
