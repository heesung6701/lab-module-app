# 기능 · 코드 · 테스트 매핑

고친 파일에서 그 영향 범위의 테스트만 골라 돌리기 위한 표다. 한 행 = 기능 하나. 선별 규칙과 유지 규칙은 CLAUDE.md 「공통 규칙」, ID 규칙은 「이름 규칙」을 따른다.

- 문제 2 · 3의 행은 두 담당의 보고를 받아 메인 대화가 한 번에 적는다(담당이 직접 쓰지 않는다).
- 코드 칸: `파일:함수`를 `<br>`로 나눈다. 모든 화면이 실행하는 코드는 뒤에 `(공용)`을 붙인다.
- 테스트 칸: `테스트 ID → 테스트 이름`을 `<br>`로 나눈다. 아직 테스트가 없는 기능은 칸을 비운다(ID 검사가 건너뛴다).
- 문제 1의 테스트(`catalog/tests/test_1_*.py`)는 베이스라인 뒤라 고치지 않는다. 그래서 테스트 주석에 ID가 없다. ID 검사는 이 파일만 읽고, 주석이 있을 때만 견준다.
- 문제 2 · 3 행(F-PRICING · F-PICKUP)은 2단계 원인 분석 보고로 적었다. 테스트 칸이 비어 있으니 3단계에 테스트를 만들면 채운다. 번호는 「지킬 기능」 표 다음 「재현 테스트」 표 순서다(PRICING: P1~P4=001~004 · C1 · G1 · G2=005~007 / PICKUP: OK · RP2~RP6 · PRIO=001~007 · C1 · C2=008~009).
- 문제 2 수정으로 새 파일 `catalog/pricing.py`(`member_price` · `discount_rate`)가 생겨 해당 행(F-PRICING-001 · 002 · 004 · 005 · 006 · 007)의 코드 칸에 더했다. 회원가 계산과 할인율 읽기의 유일한 곳이다.
- 문제 1 표에서 `R4` · `C1` 같은 번호는 `harness/CONTRACT-1.md`의 번호다. 아래 G1의 TYPE은 「재현 테스트」 표의 테스트라서 REG다.

| 기능 ID | 기능 | 코드(파일:함수) | 테스트(ID → 이름) | 검증 기준 번호 |
|---|---|---|---|---|
| F-CATALOG-001 | 판매 중인 상품만 목록에 보인다 | `catalog/views.py:product_list` | T-CATALOG-001-FUNC-001 → test_r1_only_active_products_listed | R1 |
| F-CATALOG-002 | 종류 순서대로, 같은 종류 안에서는 상품명 가나다순으로 나열한다 | `catalog/views.py:product_list` | T-CATALOG-002-FUNC-001 → test_r2_category_order_then_name_order | R2 |
| F-CATALOG-003 | 주요 재료는 가나다순 3개까지 보이고, 더 있으면 「외 N개」로 줄인다 | `catalog/models.py:Product.ingredient_names`<br>`catalog/views.py:product_list`<br>`templates/catalog/product_list.html` | T-CATALOG-003-FUNC-001 → test_r3_three_ingredients_all_shown<br>T-CATALOG-003-FUNC-002 → test_r3_four_ingredients_shortened_in_name_order<br>T-CATALOG-003-FUNC-003 → test_r3_five_ingredients_shortened_by_two<br>T-CATALOG-003-FUNC-004 → test_r3_ingredients_shown_in_name_order | R3 |
| F-CATALOG-004 | 재고는 영업 중인 매장만 더하고, 0이면 「품절」로 보인다 | `catalog/models.py:Product.stock_total`<br>`catalog/views.py:product_list`<br>`templates/catalog/product_list.html` | T-CATALOG-004-FUNC-001 → test_r4_zero_is_sold_out_and_one_is_shown<br>T-CATALOG-004-FUNC-002 → test_r4_only_open_stores_are_summed | R4 |
| F-CATALOG-005 | 별점은 숨김 리뷰를 뺀 평균과 리뷰 수로 보이고, 없으면 「리뷰 없음」이다 | `catalog/models.py:Product.rating_summary`<br>`catalog/views.py:product_list`<br>`templates/catalog/product_list.html` | T-CATALOG-005-FUNC-001 → test_r5_average_without_hidden_reviews_and_count | R5 |
| F-CATALOG-006 | 상품명을 누르면 그 상품의 상세 화면으로 간다 | `templates/catalog/product_list.html`<br>`catalog/urls.py:urlpatterns`<br>`catalog/shop_views.py:product_detail` | T-CATALOG-006-FUNC-001 → test_r6_name_links_to_its_detail_page | R6 |
| F-CATALOG-007 | 재고 · 리뷰를 바꾸면 다음 요청에 바로 보인다 | `catalog/views.py:product_list`<br>`catalog/models.py:Product.stock_total`<br>`catalog/models.py:Product.rating_summary` | T-CATALOG-007-FUNC-001 → test_r7_stock_and_review_change_visible_on_next_request | R7 |
| F-CATALOG-008 | 종류 선택(`?category=`)으로 거르고, 없는 종류는 404이다 | `catalog/views.py:product_list` | T-CATALOG-008-FUNC-001 → test_c1_category_filter_and_unknown_category_404 | C1 |
| F-CATALOG-009 | 상품 목록의 종류 이름 칸과 위쪽 「N개」 줄 수가 맞다 | `catalog/views.py:product_list`<br>`catalog/views.py:category_nav`<br>`templates/catalog/product_list.html` | T-CATALOG-009-FUNC-001 → test_c2_category_column_and_row_count_line | C2 |
| F-CATALOG-010 | 상품 상세의 별점이 목록과 같다 | `catalog/models.py:Product.rating_summary`<br>`catalog/shop_views.py:product_detail`<br>`templates/catalog/product_detail.html` | T-CATALOG-010-FUNC-001 → test_c3_detail_rating_matches_list | C3 |
| F-CATALOG-011 | 재고 행과 리뷰 행이 함께 있는 상품의 합이 부풀지 않는다 | `catalog/models.py:Product.stock_total`<br>`catalog/models.py:Product.rating_summary`<br>`catalog/views.py:product_list` | T-CATALOG-011-FUNC-001 → test_c4_stock_and_rating_not_inflated_when_both_exist | C4 |
| F-CATALOG-012 | 목록을 여는 쿼리 수가 상품 수와 무관하다 | `catalog/views.py:product_list`<br>`catalog/models.py:Product.ingredient_names`<br>`catalog/models.py:Product.stock_total`<br>`catalog/models.py:Product.rating_summary` | T-CATALOG-012-REG-001 → test_g1_query_count_does_not_grow_with_products | G1 |
| F-PRICING-001 | 일반 등급에는 모든 화면에서 정가가 보인다 | `catalog/shop_views.py:product_detail`<br>`catalog/shop_views.py:cart_view`<br>`catalog/shop_views.py:order_create`<br>`catalog/templatetags/member.py:member_price`<br>`catalog/pricing.py:member_price` | T-PRICING-001-FUNC-001 → test_p1_basic_tier_sees_list_price_everywhere | P1 |
| F-PRICING-002 | 골드 회원가는 정가에서 할인율만큼 깎고 10원 미만을 버린 값이다 | `catalog/shop_views.py:product_detail`<br>`catalog/shop_views.py:cart_view`<br>`catalog/shop_views.py:order_create`<br>`catalog/templatetags/member.py:member_price`<br>`catalog/pricing.py:member_price`<br>`templates/catalog/product_list.html`<br>`templates/catalog/product_detail.html` | T-PRICING-002-FUNC-001 → test_p2_gold_member_price_floored | P2 |
| F-PRICING-003 | 줄 금액은 단가 × 수량이고, 합계는 줄 금액을 더한 값이다 | `catalog/shop_views.py:cart_view`<br>`catalog/shop_views.py:order_create`<br>`templates/catalog/cart.html`<br>`templates/catalog/order_complete.html` | T-PRICING-003-FUNC-001 → test_p3_line_amount_and_total | P3 |
| F-PRICING-004 | 헤더 배너의 할인율은 실제로 적용하는 할인율과 같다 | `catalog/context_processors.py:member (공용)`<br>`templates/partials/header_extra.html (공용)`<br>`catalog/pricing.py:discount_rate` | T-PRICING-004-FUNC-001 → test_p4_banner_rate_matches_applied_rate | P4 |
| F-PRICING-005 | 장바구니 단가도 상세 화면의 회원가와 같다 | `catalog/shop_views.py:product_detail`<br>`catalog/shop_views.py:cart_view`<br>`catalog/shop_views.py:order_create`<br>`catalog/pricing.py:member_price` | T-PRICING-005-REG-001 → test_c1_cart_unit_matches_detail_price | C1 |
| F-PRICING-006 | 할인율 설정만 바꾸면 다섯 화면이 모두 따라간다 | `catalog/shop_views.py:cart_view`<br>`catalog/shop_views.py:order_create`<br>`catalog/templatetags/member.py:member_price`<br>`catalog/pricing.py:member_price`<br>`catalog/pricing.py:discount_rate`<br>`catalog/context_processors.py:member (공용)`<br>`templates/partials/header_extra.html (공용)` | T-PRICING-006-REG-001 → test_g1_setting_change_reaches_all_five_screens | G1 |
| F-PRICING-007 | 할인율은 설정 한 곳에서만 읽고 화면 코드에 숫자를 적지 않는다 | `catalog/shop_views.py:cart_view`<br>`catalog/shop_views.py:order_create`<br>`catalog/templatetags/member.py:member_price`<br>`catalog/pricing.py:discount_rate`<br>`templates/partials/header_extra.html (공용)` | T-PRICING-007-REG-001 → test_g2_rate_read_in_one_place_without_hardcoding | G2 |
| F-PICKUP-001 | 규칙을 모두 지킨 예약은 받고, 예약 1건과 매장 알림 1건을 저장한다 | `reservations/views.py:reservation_new` | T-PICKUP-001-FUNC-001 → test_ok_accepted_saves_reservation_and_notification | OK |
| F-PICKUP-002 | 픽업 시각은 영업시간 안, 마감 30분 전까지만 받는다 | `reservations/views.py:reservation_new` | T-PICKUP-002-FUNC-001 → test_rp2_pickup_time_within_hours_until_30min_before_close | RP2 |
| F-PICKUP-003 | 픽업은 지금부터 2시간 뒤부터 받는다 | `reservations/views.py:reservation_new` | T-PICKUP-003-FUNC-001 → test_rp3_pickup_from_two_hours_later | RP3 |
| F-PICKUP-004 | 픽업 날짜는 오늘부터 7일 이내만 받는다 | `reservations/views.py:reservation_new` | T-PICKUP-004-FUNC-001 → test_rp4_pickup_date_within_seven_days | RP4 |
| F-PICKUP-005 | 한 번에 1~10개만 받는다 | `reservations/views.py:reservation_new` | T-PICKUP-005-FUNC-001 → test_rp5_quantity_one_to_ten_only | RP5 |
| F-PICKUP-006 | 같은 시각에 몰린 예약이 하루 한도를 넘으면 남은 수량을 안내하고 거절한다 | `reservations/views.py:reservation_new` | T-PICKUP-006-FUNC-001 → test_rp6_over_daily_limit_shows_remaining | RP6 |
| F-PICKUP-007 | 여러 규칙을 함께 어기면 우선순위가 가장 높은 안내 하나만 보인다 | `reservations/views.py:reservation_new` | T-PICKUP-007-FUNC-001 → test_prio_highest_priority_message_only | PRIO |
| F-PICKUP-008 | 휴무 요일에는 거절하고, 휴무가 아닌 요일에는 받는다 | `reservations/views.py:reservation_new` | T-PICKUP-008-REG-001 → test_c1_closed_weekday_rejected_other_days_accepted | C1 |
| F-PICKUP-009 | 하루 한도는 시각이 달라도 그날 합계로 센다 | `reservations/views.py:reservation_new` | T-PICKUP-009-REG-001 → test_c2_daily_limit_counts_whole_day | C2 |

## 공용 코드 — 모든 화면이 실행한다

아래 파일이 바뀌면 매핑 행을 고르지 않고 테스트를 전부 돌린다(CLAUDE.md 「공통 규칙」 선별 규칙).

- `templates/base.html` (공용)
- `templates/partials/header_extra.html` (공용) — `base.html`이 모든 화면에 끼워 넣는다
- `templates/partials/nav_extra.html` (공용) — 같은 이유
- `catalog/context_processors.py:member` (공용) — 모든 템플릿에 회원 등급 · 장바구니 수를 넘긴다
- `bakery/settings.py` (공용)
- `bakery/urls.py` (공용)
- `bakery/diagnostics.py` (공용) — 모든 요청이 지나는 미들웨어(고치지 않는 파일)
