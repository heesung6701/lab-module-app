# 문제 2 원인 분석 — 골드 회원 금액이 화면마다 다르다

(담당 서브에이전트의 분석 메모를 메인 대화가 옮겨 적었다. 절차: `diagnosing-bugs`. 코드는 고치지 않았다.)

## 결론

골드 회원가 계산이 다섯 곳에 따로 있고 규칙이 서로 다르다. 장바구니만 반올림(3,915 → 3,920)하고 주문은 버림(3,910)이다. 장바구니 · 주문 · 배너는 설정을 읽지 않는다. 이 계산식으로 3,910원 · 3,920원 · 7,820원 · 7,840원이 모두 재현된다. 추천은 방법 A(계산을 새 파일 `catalog/pricing.py` 한 곳에 두는 방법)다.

## 피드백 루프와 재현

- 되풀이한 명령: `.venv/bin/python harness/measure.py 2 --label diag`. 몇 초 걸리고, 같은 값이 나오며, 혼자 돌릴 수 있다. 결과는 `harness/results/2/measure-diag.json`.
- 이 루프는 사용자가 본 증상(상세 3,910원, 장바구니 3,920원)을 그대로 낸다. 호두 깜빠뉴 골드 2개 한 흐름이 이미 최소라서 줄이지 않았다.
- 출력 핵심 줄:
  - 목록 3,910원 · 상세 3,910원 · 장바구니 3,920원 / 7,840원 · 주문 완료 7,820원 · 배너 「골드 회원 10% 할인」
  - `설정 반영 화면 2/5`: 장바구니 X(3,920원), 주문 X(3,910원), 배너 X
  - `설정 참조 2곳: ['catalog/shop_views.py:17', 'catalog/templatetags/member.py:16']`
  - `하드코딩 3곳: shop_views.py:70 · shop_views.py:92 · templates/partials/header_extra.html:11`
  - `15%로 바꿀 곳: 4곳 (설정 1 + 설정을 반영하지 않는 화면 3)`

## 요청 주소 → 뷰 → 템플릿 → 모델 추적

| 화면 | 주소 (`catalog/urls.py`) | 뷰 | 템플릿 | 금액을 만드는 곳 |
|---|---|---|---|---|
| 목록 | `:9` `products/` | `catalog/views.py:product_list` | `product_list.html:22` | 필터 `catalog/templatetags/member.py:14-18`. 설정(`:16`)을 읽고 `price*(100-rate)//100`을 쓰며 `-%10`으로 버린다 |
| 상세 | `:10` | `shop_views.py:14-28` | `product_detail.html:9` | `shop_views.py:17-19`. 설정(`:17`)을 읽고 같은 식으로 버린다 |
| 장바구니 | `:12` | `shop_views.py:59-75` | `cart.html:13,15,20` | `:70`. `Decimal(price*0.9).quantize(Decimal("1E1"), ROUND_HALF_UP)`. 설정을 읽지 않고 0.9를 직접 적었다 |
| 주문 완료 | `:15-16` | `shop_views.py:78-106` | `order_complete.html:12,14,19` | `:92`. `int(price*0.9)//10*10`. 설정을 읽지 않고 0.9를 직접 적었다 |
| 배너 | 모든 화면(`base.html:57` include) | 컨텍스트 프로세서 `catalog/context_processors.py:6-13`은 등급만 넘긴다 | `header_extra.html:11` | 「10%」 문구를 직접 적었다 |

- 미들웨어(`bakery/settings.py:23-27`)는 진단 · 공통 · 세션 · CSRF뿐이고, 세션은 서명 쿠키라 금액을 바꾸지 않는다.
- 템플릿 필터 `won`(`bakery_format.py:9-12`)은 `f"{int(value):,}원"`만 한다. 값을 바꾸지 않는다.
- 모델(`models.py:114-115`)은 `unit_price` · `line_total` 저장 필드만 있고 계산이 없다.
- 설정은 `bakery/settings.py:69` `MEMBER_DISCOUNT_RATES = {"basic": 0, "gold": 10}`이다.

## 계산식과 잰 값 비교 (호두 깜빠뉴 정가 4,350원, 골드 10%)

`4350*0.9`는 `3915.0`이고 부동소수점 오차가 없다(`python -c`로 확인).

| 화면 | 계산 (단계별) | 계산 결과 | 잰 값 | 맞나 |
|---|---|---|---|---|
| 목록 칸 | 4350×(100−10)//100 = 3915 → 3915 − 3915%10 = 3915 − 5 | 3,910 | 3,910 | 맞다 |
| 상세 | 위와 같은 식(`shop_views.py:18-19`) | 3,910 | 3,910 | 맞다 |
| 장바구니 단가 | 4350×0.9 = 3915.0 → Decimal 3915 → 10원 단위 ROUND_HALF_UP(끝자리 5는 올림) = 3920 | 3,920 | 3,920 | 맞다 |
| 장바구니 합계 | 3,920×2 = 7,840 (`:73-74`) | 7,840 | 7,840 | 맞다 |
| 주문 단가 · 금액 | int(3915.0) = 3915 → 3915//10 = 391 → ×10 = 3910, ×2 = 7,820 (`:92,95`) | 7,820 | 7,820 | 맞다 |
| 배너 | 템플릿에 적은 글자 그대로 | 「골드 회원 10% 할인」 | 같은 문구 | 맞다 |

- 이 계산 하나로 두 금액(상세 3,910원 · 장바구니 3,920원)이 모두 나오고, 다른 화면도 재현된다.
- 경계: 5,000원은 장바구니 4,500 · 주문 4,500, 2,990원은 2,690 · 2,690으로 같다. 일의 자리가 정확히 5인 정가(3,915처럼)에서만 반올림과 버림이 갈린다. 문의가 호두 깜빠뉴에서 나온 이유다.
- 15%로 덮어쓴 측정: 목록 · 상세는 따라가고(3,690원), 장바구니는 3,920원 · 주문은 3,910원 · 배너는 10% 그대로다.
- 버린 후보: 세션 · 미들웨어가 금액을 바꾼다(코드가 금액을 건드리지 않음) · `won` 필터가 반올림한다(`int()`와 쉼표뿐) · 저장된 값이 달라서다(장바구니는 저장 없이 세션에서 계산).

## 원인

같은 회원가 계산이 뷰 · 필터 · 템플릿에 따로 적혀 있고, 장바구니는 반올림 · 주문은 버림으로 끝자리 규칙이 달라 3,920원과 3,910원이 갈린다. 장바구니 · 주문 · 배너는 설정을 읽지 않고 0.9 · 10%를 직접 적어서 설정을 바꿔도 따라오지 않는다.

## 방법 두 가지 비교

| | 방법 A (`catalog/pricing.py` 새 파일) | 방법 B (`shop_views.py`가 필터 함수를 가져다 씀) |
|---|---|---|
| 바꾸는 파일 | 5개: pricing.py(새) · shop_views.py · templatetags/member.py · context_processors.py · header_extra.html | 3개: shop_views.py · context_processors.py · header_extra.html |
| P2(버림) 계산이 한 곳인가 | 한 곳(pricing.py) | 한 곳(member.py의 필터) |
| P3(줄 금액 · 합계) | 뷰의 곱셈과 합이 그대로 | 같다 |
| P4(배너 할인율) | 설정값을 컨텍스트로 넘겨 한 곳에서 읽는다 | 같다 |
| 설정을 읽는 곳 | 1곳(pricing.py) | 필터 한 곳으로 모으면 1곳 |
| 화면 값 | 장바구니만 3,920 → 3,910, 7,840 → 7,820. 나머지 그대로 | 같다 |
| 대가 | 파일이 2개 더 많다 | 뷰가 템플릿 필터 모듈에서 가져오는 의존이 생긴다. 필터를 고치면 주문 금액도 함께 바뀐다 |

추천은 A다. 파일 수는 B가 적지만, 업무 규칙을 화면 부품이 아닌 중립 모듈에 두는 편이 맞다.

- 주의: 설정을 읽는 곳이 정확히 1곳이어야 G2(`설정 참조 1곳, 하드코딩 0곳`)가 통과한다. 배너 문구는 숫자를 변수로 받아야 하고, `10%`나 `0.9`를 글자로 적으면 걸린다.
- 추측: `harness/problems/p2_member_price.py:26-27`의 `APP_CODE`에 `catalog/pricing.py`가 이미 올라 있어 `[범위]` 검사가 이 새 파일을 전제로 한 것으로 보인다.

## 수정 파일 · 건드리지 않을 파일 · 함께 영향받는 화면

- 수정(5): `catalog/pricing.py`(새) · `catalog/shop_views.py` · `catalog/templatetags/member.py` · `catalog/context_processors.py` · `templates/partials/header_extra.html`
- 건드리지 않음: `bakery/settings.py`(제약 3) · `cart.html` · `order_complete.html` · `product_detail.html` · `product_list.html`(제약 4) · `bakery_format.py` · `catalog/views.py` · `catalog/models.py` · `catalog/urls.py` · `reservations/` · seed · `bakery/diagnostics.py` · `harness/` · `docs/` · 테스트
- 함께 영향받는 화면: 목록 · 상세 · 장바구니 · 주문 완료, 그리고 컨텍스트 프로세서와 `header_extra.html`을 쓰는 모든 화면의 배너(홈 · 픽업 예약 포함).

## 골드 할인율을 15%로 바꾸려면 몇 곳을 고치나

코드에서 직접 센 수는 4곳(설정 1 + 설정을 반영하지 않는 곳 3)이고, 측정 출력과 같다. 설정을 읽는 곳 2곳은 값을 바꾸면 따라간다.

| 구분 | 위치 |
|---|---|
| 설정 1곳 | `bakery/settings.py:69` `MEMBER_DISCOUNT_RATES` |
| 설정을 읽는 곳 2곳(따라간다) | `catalog/shop_views.py:17`(상세) · `catalog/templatetags/member.py:16`(목록) |
| 설정을 반영하지 않는 곳 3곳 | `catalog/shop_views.py:70`(장바구니, 0.9) · `catalog/shop_views.py:92`(주문, 0.9) · `templates/partials/header_extra.html:11`(배너 「10%」) |

고친 뒤 목표는 `15%로 바꿀 곳 1`, `설정 참조 1곳`, `하드코딩 0곳`이다.

## 영향을 받는 기능

모두 「지킬 기능」 표의 P1~P4(+ 재현 C1 · G1 · G2)에 해당하고 「새 기능」은 없다. 다만 `notes/keep-2.md`에는 예시 한 줄(F-PRICING-001)뿐이라, P2 · P3 · P4 기능과 정답 데이터셋을 3단계에서 더 적어야 한다.

## 실행한 것 · 추측

- 실행: `measure.py 2 --label diag`, 코드 읽기(`cat` · `grep`), `python -c`로 계산 확인.
- 측정은 커밋하지 않은 변경이 있는 상태에서 돌았다.
- 추측: `catalog/pricing.py:member_price`라는 함수 이름(만든 뒤 바뀔 수 있다) · 하네스 `APP_CODE`가 새 파일 전제라는 읽기 · 다른 템플릿에 따로 `{% load member %}`가 있는지는 일일이 열어 보지 않았다.
