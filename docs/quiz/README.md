# Quiz Index

| Quiz | Title | Status | Doc |
| --- | --- | --- | --- |
| 01 | 쿠폰의 발급 수량 조회 성능 분석 및 성능 향상 (IndexPerformanceTest) | done | [docs/quiz/01/README.md](./01/README.md) |
| 02 | 쿠폰의 사용 수량 조회 성능 분석 및 성능 향상 (IndexPerformanceTest) | pending |  |
| 03 | 현재 발급 가능한 쿠폰 조회 성능 분석 및 성능 향상 (IndexPerformanceTest) | done | [docs/quiz/03/README.md](./03/README.md) |
| 04 | 회원이 가지고 있는 사용 가능한 쿠폰 조회 성능 분석 및 성능 향상 (IndexPerformanceTest) | pending |  |
| 05 | 월별 쿠폰 할인을 가장 많이 받은 회원 조회 성능 분석 및 성능 향상 (IndexPerformanceTest) | pending |  |
| 06 | MultipleIssueRequestsTest 테스트 실행 후 문제 파악 및 분석 | pending |  |
| 07 | MultipleIssueRequestsTest에 있는 문제 해결 | pending |  |
| 08 | MultipleUseRequestsTest 테스트 실행 후 문제 파악 및 분석 | pending |  |
| 09 | MultipleUseRequestsTest에 있는 문제 해결 | pending |  |
| 10 | 발급 제한 시간 이후에 회원에게 쿠폰이 발급되는 문제 파악 및 분석 (MemberCouponController) | pending |  |
| 11 | 발급 제한 시간 이후에 회원에게 쿠폰이 발급되는 문제 해결 (MemberCouponController) | pending |  |
| 12 | 데이터 분석을 위해서 변경 일시를 참고하여 매일 회원이 사용한 쿠폰을 별도의 저장소로 마이그레이션 하는데, 어제 사용한 쿠폰이 오늘 마이그레이션 되지 않는 문제 파악 및 분석 (MemberCouponController) | pending |  |
| 13 | 데이터 분석을 위해서 변경 일시를 참고하여 매일 회원이 사용한 쿠폰을 별도의 저장소로 마이그레이션 하는데, 어제 사용한 쿠폰이 오늘 마이그레이션 되지 않는 문제 해결 (MemberCouponController) | pending |  |
| 14 | 마케팅에서 데이터를 분석하던 중, 지난 달에 사용한 쿠폰이 이번 달에 할인 받은 내역으로 반영된 문제 파악 및 분석 (MemberCouponController) | pending |  |
| 15 | 마케팅에서 데이터를 분석하던 중, 지난 달에 사용한 쿠폰이 이번 달에 할인 받은 내역으로 반영된 문제 해결 (MemberCouponController) | pending |  |
| 16 | 회원에게 쿠폰을 발급하는 과정에서 트랜잭션이 동작하지 않는 문제 파악 및 분석 (MemberCouponController) | pending |  |
| 17 | 회원에게 쿠폰을 발급하는 과정에서 트랜잭션이 동작하지 않는 문제 해결 (MemberCouponController) | pending |  |
| 18 | 회원이 쿠폰을 사용하면 마케팅에서 활용하기 위해 MonthlyMemberBenefit에 데이터를 적재하는데, 쿠폰을 사용했으나 데이터가 적재되지 않는 문제 파악 및 분석 (MemberCouponController) | pending |  |
| 19 | 회원이 쿠폰을 사용하면 마케팅에서 활용하기 위해 MonthlyMemberBenefit에 데이터를 적재하는데, 쿠폰을 사용했으나 데이터가 적재되지 않는 문제 해결 (MemberCouponController) | pending |  |

# 학습 목표

- 실행 계획(Explain Plan)을 통해 쿼리를 분석하고, 적절한 인덱스를 설계할 수 있다.
- 인덱스 추가로 인한 쓰기 성능 저하, 저장 공간 증가 등 부작용을 이해하고 읽기 성능과 쓰기 성능 사이의 균형점을 찾을 수 있다.
- 이외 코드에 있는 버그 또는 문제가 되는 내용을 찾아서 개선한다.

# 학습 대상

- 실행 계획(Explain Plan)을 해석하며 쿼리 동작 방식과 성능 병목의 원인을 명확히 이해하고 싶은 경우
- PK/FK를 넘어 복합 인덱스, 커버링 인덱스를 설계하고 성능 차이를 검증해보고 싶은 경우
- 읽기 성능과 쓰기 성능 사이의 트레이드오프를 고려하여 최적의 인덱스 전략을 세워보고 싶은 경우

# 더미 데이터

- https://techcourse-storage.s3.ap-northeast-2.amazonaws.com/coupon.sql
- https://techcourse-storage.s3.ap-northeast-2.amazonaws.com/member_coupon.sql
- https://techcourse-storage.s3.ap-northeast-2.amazonaws.com/member.sql
- https://techcourse-storage.s3.ap-northeast-2.amazonaws.com/monthly_member_benefit.sql

### 데이터 추가 방법

```bash
docker run --rm -i -e MYSQL_PWD="root" mysql:8.4 \
  mysql -h host.docker.internal -P 33306 -u root \
  --protocol=TCP \
  --force \
  --init-command="SET FOREIGN_KEY_CHECKS=0;SET UNIQUE_CHECKS=0;" \
  < "coupon.sql"

docker run --rm -i -e MYSQL_PWD="root" mysql:8.4 \
  mysql -h host.docker.internal -P 33306 -u root \
  --protocol=TCP \
  --force \
  --init-command="SET FOREIGN_KEY_CHECKS=0;SET UNIQUE_CHECKS=0;" \
  < "member_coupon.sql"

docker run --rm -i -e MYSQL_PWD="root" mysql:8.4 \
  mysql -h host.docker.internal -P 33306 -u root \
  --protocol=TCP \
  --force \
  --init-command="SET FOREIGN_KEY_CHECKS=0;SET UNIQUE_CHECKS=0;" \
  < "member.sql"

docker run --rm -i -e MYSQL_PWD="root" mysql:8.4 \
  mysql -h host.docker.internal -P 33306 -u root \
  --protocol=TCP \
  --force \
  --init-command="SET FOREIGN_KEY_CHECKS=0;SET UNIQUE_CHECKS=0;" \
  < "monthly_member_benefit.sql"
```
