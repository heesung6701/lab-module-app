"""문제 2 재현 테스트 — 골드 회원 금액이 화면마다 다르다 (고치기 전에는 실패가 정상, 고친 뒤 통과)."""

from django.test import TestCase, override_settings

from catalog.tests.factories import make_category, make_product
from catalog.tests.pricing_flow import screen_prices
from harness.problems.p2_member_price import describe_follow, follow_report, source_report


class MemberPriceProblemTests(TestCase):
    def walnut(self):
        return make_product("호두 깜빠뉴", make_category("식빵", "bread", 1), price=4350, slug="walnut-campagne")

    # 기능: 장바구니 단가도 상세 화면의 회원가와 같다 (C1) · F-PRICING-005 · T-PRICING-005-REG-001
    def test_c1_cart_unit_matches_detail_price(self):
        self.walnut()  # Given: 골드, 호두 깜빠뉴(4,350원) 2개
        seen = screen_prices(self.client, "walnut-campagne", quantity=2, tier="gold")  # When: 상세 → 장바구니 → 주문
        # Then: 장바구니 단가 = 상세 회원가(3,910원), 장바구니 합계 = 주문 금액(7,820원)
        self.assertEqual(seen["cart_unit"], seen["detail"], f"장바구니 단가 {seen['cart_unit']} · 상세 {seen['detail']}")
        self.assertEqual(seen["cart_total"], seen["order_total"], f"장바구니 합계 {seen['cart_total']} · 주문 {seen['order_total']}")

    # 기능: 할인율 설정만 바꾸면 다섯 화면이 모두 따라간다 (G1) · F-PRICING-006 · T-PRICING-006-REG-001
    def test_g1_setting_change_reaches_all_five_screens(self):
        self.walnut()  # Given: 할인율을 테스트 안에서만 15%로 덮어쓴다
        with override_settings(MEMBER_DISCOUNT_RATES={"basic": 0, "gold": 15}):
            seen = screen_prices(self.client, "walnut-campagne", quantity=2, tier="gold")  # When: 골드로 따라 한다
        report = follow_report(seen)
        # Then: 목록 · 상세 · 장바구니 · 주문 · 배너 모두 따른다(5/5)
        self.assertTrue(all(ok for ok, _ in report.values()), describe_follow(report))

    # 기능: 할인율은 설정 한 곳에서만 읽고, 화면 코드에 숫자를 적지 않는다 (G2) · F-PRICING-007 · T-PRICING-007-REG-001
    def test_g2_rate_read_in_one_place_without_hardcoding(self):
        found = source_report()  # Given/When: 앱 코드(catalog · templates)를 훑는다
        # Then: 설정 참조 1곳, 하드코딩 0곳
        self.assertEqual(len(found["setting_reads"]), 1, f"설정 참조 {found['setting_reads']}")
        self.assertEqual(found["literals"], [], f"하드코딩 {found['literals']}")
