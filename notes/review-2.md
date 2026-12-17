# 문제 2 코드 리뷰 (review-diff)

기준: `baseline-2` 대비 바뀐 줄과 `check.py 2 --label after` 출력. 파일은 고치지 않는 리뷰다(이 대화를 모르는 눈으로 읽었다).

## 결론

**필수 수정 없음.**

## 확인한 결과

- 검사 출력: 회귀 4개 중 4개 통과 · 재현 3개 중 3개 통과 · `[범위]` 통과(수정 파일 5개 중 5개, 범위 밖 0개). `check.py all`은 문제 3 재현 2개만 실패한다(문제 3은 아직 고치지 않았다).
- 바뀐 파일(`git diff baseline-2` · `git status`): 수정 4개(`catalog/shop_views.py` · `catalog/templatetags/member.py` · `catalog/context_processors.py` · `templates/partials/header_extra.html`) + 새 파일 1개(`catalog/pricing.py`). `CONTRACT-2.md`가 승인한 「수정 파일」과 같다. `notes/FEATURE_MAP.md` 변경은 notes라 위반이 아니다.
- 테스트 · 검증 도구 · seed · `bakery/settings.py`는 diff에 없다. 테스트 데이터에 맞춘 분기나 상수도 없다.

## 1. 범위 — 통과

- 상세 · 장바구니 · 주문 · 목록 필터가 모두 `pricing.member_price`를 부른다. 장바구니의 `ROUND_HALF_UP`과 주문의 `0.9`가 사라졌다.
- 컨텍스트 프로세서가 `member_discount_rate`를 넘기고, 배너는 `{{ member_discount_rate }}%`를 쓴다.

## 2. 기능이 그대로인가 — 통과

- 「영향 범위」 표의 기능(P1 · P2 · P3 · P4 · C1 · G1)이 모두 통과한다.
- 골드 장바구니 단가만 3,920 → 3,910, 합계만 7,840 → 7,820으로 바뀐다. 분석 메모(`analysis-2.md`)가 예고한 변화와 같다.
- 일반 등급은 `if not rate: return price`로 정가를 그대로 쓴다. 목록은 일반 등급에서 회원가 칸을 숨기므로 표시가 달라지지 않는다.

## 3. 요청을 끝냈나 — 통과

| 항목 | 결과 |
|---|---|
| 완료 조건 1 (모든 화면이 P1~P4대로 같다) | 충족. 계산이 `pricing.member_price` 한 곳이다 |
| 완료 조건 2 (설정 한 곳으로 다섯 화면이 따라간다) | 충족. G1 5/5 |
| 제약 1 (할인율은 설정 한 곳) | 충족. `catalog/` · `templates/`에서 `MEMBER_DISCOUNT_RATES`를 읽는 곳은 `catalog/pricing.py:8` 하나 |
| 제약 2 (화면 코드에 숫자 · 끝자리 규칙을 적지 않는다) | 충족. 뷰 · 템플릿에 `0.9` · `10%` · `% 10`이 없다(grep, 매치는 `pricing.py` 안뿐) |
| 제약 3 (설정값은 운영팀이 바꾼다) | 충족. `bakery/settings.py` 변경 없음 |
| 제약 4 (표시 형식 · 화면 구성 유지) | 충족. 표시 템플릿 그대로 |

## 필수 수정

- 없음.

## 참고

- `member_discount_rate`는 일반 등급에서도 계산해 컨텍스트에 넣는다(`catalog/context_processors.py:13`). 템플릿이 골드일 때만 쓰므로 화면에는 영향이 없다. 조치 불필요.
- `catalog/pricing.py:8`은 `MEMBER_DISCOUNT_RATES[tier]`로 읽는다. 세션의 등급은 `set_tier`가 `TIERS`로 거르므로 지금은 KeyError가 날 경로가 없다(추측: 다른 경로로 `member_tier`가 들어오는지는 전부 확인하지 못했다).
- 홈 · 픽업 예약 화면의 배너는 테스트가 없다. `CONTRACT-2.md`에서 「상세로 갈음」으로 이미 기록한 사항이다.

---

# 두 번째 리뷰 (requesting-code-review)

범위: `baseline-2` ~ `fixed-2`(`1deb08f` ~ `a980935`). 명세는 `docs/request-2.md` · `docs/rules-2.md` · `harness/CONTRACT-2.md`, 규칙은 `CLAUDE.md`로 봤다(이슈 트래커 없음). 리뷰 담당이 스킬을 다시 부르지 않고 직접 리뷰했다.

## 결론

**병합 가능: Yes.** Critical 없음, Important 없음.

## 필수 수정 (Critical · Important)

없음.

## 참고

- **범위:** `git diff --stat baseline-2 fixed-2`의 앱 코드 변경은 승인한 5개(`catalog/pricing.py` 새 파일 · `catalog/shop_views.py` · `catalog/templatetags/member.py` · `catalog/context_processors.py` · `templates/partials/header_extra.html`)뿐이다. 나머지는 `notes/FEATURE_MAP.md` · `notes/review-2.md`라 위반이 아니다. `catalog/tests` · `harness` · `bakery` · `docs` 변경은 0이다.
- **업무 규칙:**
  - P1: `pricing.py:13`의 `if not rate: return price`로 일반 등급은 정가를 쓴다. 기존 일반 분기와 같은 결과다.
  - P2: `price * (100 - rate) // 100`에서 10원 미만을 버린다(`pricing.py:16-17`). 상세 · 장바구니 · 주문 · 목록 필터가 모두 이 함수를 부른다.
  - P3: 뷰의 `unit_price * quantity`와 합계 로직은 그대로다.
  - P4: 컨텍스트 프로세서가 `member_discount_rate`를 넘기고 배너가 `{{ member_discount_rate }}%`를 쓴다.
- **제약:** 제약 1(설정을 읽는 곳은 `pricing.py:8` 하나, grep 확인) · 제약 2(뷰 · 템플릿에 `0.9` · `10%` · `% 10` 없음) · 제약 3(`bakery/settings.py` 변경 없음) · 제약 4(표시 템플릿 · 금액 형식 그대로)를 모두 지켰다.
- **바뀐 줄:** 원인에 직접 관련된 것뿐이다. 쓰지 않게 된 import(`Decimal` · `ROUND_HALF_UP` · `settings`)만 정리했다. 테스트 데이터에 맞춘 분기나 상수가 없다.
- **동작 변화:** 골드 장바구니 단가 3,920 → 3,910, 합계 7,840 → 7,820만 바뀐다. `analysis-2.md`가 예고한 변화다.
- **Minor 1:** `catalog/context_processors.py:13`은 일반 등급에서도 할인율(0)을 계산한다. 화면 영향은 없다. 조치 불필요.
- **Minor 2:** `pricing.py:8`은 알 수 없는 등급이면 KeyError가 난다. 원래 코드(상세 · 필터)와 같은 동작이다. 추측: `set_tier`가 `TIERS`로 거르므로 현재 경로로는 닿지 않는다(다른 경로로 세션 값이 들어오는지는 전부 확인하지 못했다).
- **잘된 점:** 설정 읽기와 끝자리 처리를 한 모듈로 모아 뷰가 필터를 거꾸로 가져다 쓰지 않는 방법 A 구조다. docstring이 규칙 번호를 가리킨다. 15%로 바꿔도 4,350 → 3,690이 된다.
- **제쳐 둔 것:** 홈 · 픽업 예약 화면 배너의 테스트 부재(`CONTRACT-2.md`에 「상세로 갈음」으로 기록됨) · `fixed-2` 이후의 문제 3 변경(범위 밖).

## 직접 확인한 것

- 읽은 파일: `.claude/skills/requesting-code-review/` · `CLAUDE.md` · `harness/CONTRACT-2.md` · `docs/request-2.md` · `docs/rules-2.md` · `notes/analysis-2.md`(일부) · `notes/review-2.md` · `bakery/settings.py:69`.
- 실행한 명령: `git diff baseline-2 fixed-2 -- catalog templates`, `git diff --stat baseline-2 fixed-2`, `grep -rn "0\.9\|10%\|MEMBER_DISCOUNT" catalog templates`(테스트 제외), `.venv/bin/python harness/check.py 2`.
- `check.py 2` 결과: 회귀 4/4 · 재현 3/3 · `test_2_ids` 6/6. `check.py 2 --label after`와 `check.py all`은 돌리지 않았다(`[범위]` 통과는 앞의 `review-diff` 기록으로 갈음).
