"""문제 2 회귀 테스트 — 회원가의 지킬 기능 (고치기 전후 모두 통과해야 한다).

맞다고 볼 값은 업무 규칙(docs/rules-2.md)으로 계산한 값이다. 화면에 보이는 글자로만 확인한다.
테스트 이름의 번호(p1 · p2 …)는 harness/CONTRACT-2.md 「지킬 기능」 표의 번호다.
장바구니 단가가 골드에서 규칙과 다른 것은 알려진 버그(재현 테스트 C1)라서, 골드 회원가는 목록 · 상세 · 주문에서 확인한다.
"""

import re

from django.test import TestCase

from catalog.tests.factories import make_category, make_product
from catalog.tests.pricing_flow import screen_prices, set_tier


def won(amount):
    return f"{amount:,}원"


def two_line_totals(client, tier, lines):
    """상품 여러 개를 담아 주문까지 간다 → (장바구니 합계, 주문 금액) 화면 글자. screen_prices는 상품 하나만 다뤄서 줄을 여럿 담는 데만 쓴다."""
    set_tier(client, tier)
    client.post("/cart/clear/")
    for product, quantity in lines:
        client.post(f"/cart/add/{product.slug}/", {"quantity": quantity})
    cart = client.get("/cart/").content.decode("utf-8")
    order = client.post("/order/", follow=True).content.decode("utf-8")
    pick = lambda html, element_id: " ".join(re.search(rf'id="{element_id}"[^>]*>(.*?)</', html, re.S).group(1).split())
    return pick(cart, "cart-total"), pick(order, "order-total")


class PricingFeatureTests(TestCase):
    # 기능: 일반 등급에는 모든 화면에서 정가가 보인다 (P1) · F-PRICING-001 · T-PRICING-001-FUNC-001
    def test_p1_basic_tier_sees_list_price_everywhere(self):
        cake = make_category("케이크", "cake", 1)
        # 정답 데이터셋 한 줄 = subTest 한 행: (정가, 수량, 등급, 기대 단가, 기대 줄 금액, 기대 배너)
        rows = [
            (4350, 2, "basic", "4,350원", "8,700원", ""),  # 일반 등급 4,350원 → 4,350원 (규칙 P1)
            (2995, 3, "basic", "2,995원", "8,985원", ""),  # 단가 2,995원 · 줄 금액 8,985원 · 배너 없음
        ]
        for price, quantity, tier, unit, line, banner in rows:
            with self.subTest(price=price, tier=tier):
                product = make_product(f"일반 {price}", cake, price=price)  # Given: 정가 price원 상품
                seen = screen_prices(self.client, product.slug, quantity=quantity, tier=tier)  # When: 일반으로 목록~주문까지 따라 한다
                # Then: 다섯 곳 모두 정가 · 줄 금액 · 배너 없음
                self.assertEqual(
                    [seen["list"], seen["detail"], seen["cart_unit"], seen["order_unit"]], [unit] * 4
                )
                self.assertEqual([seen["cart_line"], seen["cart_total"], seen["order_total"]], [line] * 3)
                self.assertEqual(seen["banner"], banner)
        with self.subTest(price=4350, tier="gold"):
            product = make_product("골드 비교", cake, price=4350)  # Given: 같은 상품 4,350원
            seen = screen_prices(self.client, product.slug, quantity=1, tier="gold")  # When: 골드로 연다
            # Then: 골드는 3,910원(4,350 × 90 ÷ 100 = 3,915 → 10원 미만 버림), 장바구니는 C1이 맡아 제외
            self.assertEqual([seen["list"], seen["detail"], seen["order_unit"]], ["3,910원"] * 3)

    # 기능: 골드 회원가는 정가에서 할인율만큼 깎고 10원 미만을 버린 값이다 (P2) · F-PRICING-002 · T-PRICING-002-FUNC-001
    def test_p2_gold_member_price_floored(self):
        cake = make_category("케이크", "cake", 1)
        # 정답 데이터셋 한 줄 = subTest 한 행: 정가 → 회원가 (정가 × 90 ÷ 100, 10원 미만 버림)
        rows = [
            (4350, 3910),  # 3,915 → 버릴 끝자리가 있다
            (5000, 4500),  # 4,500 → 버릴 끝자리가 없다
            (2990, 2690),  # 2,691 → 2,690 (규칙 예시)
        ]
        for price, want in rows:
            with self.subTest(price=price):
                product = make_product(f"케이크 {price}", cake, price=price)  # Given: 정가 price원 상품
                seen = screen_prices(self.client, product.slug, quantity=1, tier="gold")  # When: 골드로 따라 한다
                # Then: 목록 · 상세 · 주문 단가가 회원가(장바구니는 C1이 맡는다)
                self.assertEqual([seen["list"], seen["detail"], seen["order_unit"]], [won(want)] * 3)

    # 기능: 줄 금액은 단가 × 수량이고, 합계는 줄 금액을 더한 값이다 (P3) · F-PRICING-003 · T-PRICING-003-FUNC-001
    def test_p3_line_amount_and_total(self):
        cake = make_category("케이크", "cake", 1)
        # Given: 정가 4,350원(골드 3,910원)과 정가 5,000원(골드 4,500원) 상품
        a = make_product("케이크 A", cake, price=4350)
        b = make_product("케이크 B", cake, price=5000)
        with self.subTest(case="골드 3,910원 2개"):
            seen = screen_prices(self.client, a.slug, quantity=2, tier="gold")  # When: 골드 주문
            self.assertEqual(seen["order_total"], "7,820원")  # Then: 3,910 × 2 = 7,820
        with self.subTest(case="골드 3,910원 2개 + 4,500원 1개"):
            _, order_total = two_line_totals(self.client, "gold", [(a, 2), (b, 1)])  # When: 두 줄 주문
            self.assertEqual(order_total, "12,320원")  # Then: 7,820 + 4,500 = 12,320
        with self.subTest(case="일반 4,350원 2개 + 5,000원 1개 장바구니"):
            cart_total, order_total = two_line_totals(self.client, "basic", [(a, 2), (b, 1)])  # When: 일반 두 줄
            self.assertEqual([cart_total, order_total], ["13,700원"] * 2)  # Then: 8,700 + 5,000 = 13,700

    # 기능: 헤더 배너의 할인율은 실제로 적용하는 할인율과 같다 (P4) · F-PRICING-004 · T-PRICING-004-FUNC-001
    def test_p4_banner_rate_matches_applied_rate(self):
        cake = make_category("케이크", "cake", 1)
        product = make_product("케이크", cake, price=4350)  # Given: 할인율 10%(설정)인 골드 등급
        seen = screen_prices(self.client, product.slug, quantity=1, tier="gold")  # When: 골드로 화면을 연다
        self.assertEqual(seen["banner"], "골드 회원 10% 할인")  # Then: 배너 문구
        self.assertEqual(seen["order_unit"], "3,910원")  # Then: 실제 적용 = 4,350 × 90 ÷ 100 → 3,910원(10% 할인)
