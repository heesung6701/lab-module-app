"""문제 1 회귀 테스트 — 상품 목록의 지킬 기능 (고치기 전후 모두 통과해야 한다).

맞다고 볼 값은 업무 규칙(docs/rules-1.md)으로 계산한 값이다. 화면에 보이는 글자로만 확인한다.
테스트 이름의 번호(r1 · c1 …)는 harness/CONTRACT-1.md 「지킬 기능」 표의 번호다.
"""

import re

from django.test import TestCase

from catalog.models import Review, Stock
from catalog.tests.factories import make_category, make_product, make_store
from catalog.tests.pages import by_name, names, read_rows

RATING_HEAD = re.compile(r"<h2>리뷰\s*<span[^>]*>(.*?)</span>", re.S)
ROW_COUNT = re.compile(r'id="row-count">\s*(.*?)\s*<')


def list_rows(client, url="/products/"):
    return read_rows(client.get(url).content)


def detail_rating(client, slug):
    html = client.get(f"/products/{slug}/").content.decode("utf-8")
    return " ".join(RATING_HEAD.search(html).group(1).split())


class ListFeatureTests(TestCase):
    def one_row(self, name, **kwargs):
        """상품 하나를 만들고 목록에서 그 행을 읽는다."""
        make_product(name, make_category("케이크", display_order=1), **kwargs)
        return by_name(list_rows(self.client))[name]

    # 판매 중인 상품만 목록에 보인다
    def test_r1_only_active_products_listed(self):
        cake = make_category("케이크", "cake", 1)
        active = [f"판매 상품 {i}" for i in range(1, 6)]
        for name in active:
            make_product(name, cake)
        make_product("중지 상품", cake, is_active=False)
        got = names(list_rows(self.client))
        self.assertEqual(sorted(got), sorted(active), f"판매 중 5개 + 중지 1개 → 화면 {len(got)}줄 {got}")

    # 종류 순서대로, 같은 종류 안에서는 상품명 가나다순으로 나열한다
    def test_r2_category_order_then_name_order(self):
        # 식빵(2)을 먼저 만들고 케이크(1)를 나중에 만든다: id 순서 · 종류 이름순과 표시 순서가 다르다
        bread = make_category("식빵", "bread", 2)
        cake = make_category("케이크", "cake", 1)
        for name, category in [("우유 식빵", bread), ("호두 롤", cake), ("단팥 식빵", bread), ("녹차 롤", cake)]:
            make_product(name, category)
        self.assertEqual(
            names(list_rows(self.client)),
            ["녹차 롤", "호두 롤", "단팥 식빵", "우유 식빵"],
            "종류 순서(케이크 → 식빵), 그 안에서 상품명 가나다순",
        )

    # 주요 재료는 가나다순 3개까지 보이고, 더 있으면 「외 N개」로 줄인다
    def test_r3_three_ingredients_all_shown(self):
        row = self.one_row("재료 3개", ingredients=["호두", "버터", "밀가루"])
        self.assertEqual(row["ingredients"], "밀가루, 버터, 호두", "재료 3개 → 3개 모두, 「외 0개」 없음")

    # 주요 재료는 가나다순 3개까지 보이고, 더 있으면 「외 N개」로 줄인다
    def test_r3_four_ingredients_shortened_in_name_order(self):
        row = self.one_row("재료 4개", ingredients=["호두", "설탕", "버터", "밀가루"])
        self.assertEqual(row["ingredients"], "밀가루, 버터, 설탕 외 1개", "재료 4개 → 가나다순 3개 + 「외 1개」")

    # 주요 재료는 가나다순 3개까지 보이고, 더 있으면 「외 N개」로 줄인다
    def test_r3_five_ingredients_shortened_by_two(self):
        row = self.one_row("재료 5개", ingredients=["호두", "버터", "밀가루", "설탕", "달걀"])
        self.assertEqual(row["ingredients"], "달걀, 밀가루, 버터 외 2개", "재료 5개 → 3개 + 「외 2개」")

    # 주요 재료는 가나다순 3개까지 보이고, 더 있으면 「외 N개」로 줄인다
    def test_r3_ingredients_shown_in_name_order(self):
        row = self.one_row("재료 순서", ingredients=["호두", "버터", "밀가루"])
        self.assertEqual(row["ingredients"].split(", "), sorted(["호두", "버터", "밀가루"]), "넣은 순서와 다르게 가나다순")

    # 재고는 영업 중인 매장만 더하고, 0이면 「품절」로 보인다
    def test_r4_zero_is_sold_out_and_one_is_shown(self):
        shop = make_store("본점")
        cake = make_category("케이크", "cake", 1)
        make_product("재고 0", cake, stocks=[(shop, 0)])
        make_product("재고 1", cake, stocks=[(shop, 1)])
        make_product("재고 행 없음", cake)
        got = {name: row["stock"] for name, row in by_name(list_rows(self.client)).items()}
        self.assertEqual(got, {"재고 0": "품절", "재고 1": "1개", "재고 행 없음": "품절"}, "재고 0개 → 품절, 1개 → 1개")

    # 재고는 영업 중인 매장만 더하고, 0이면 「품절」로 보인다
    def test_r4_only_open_stores_are_summed(self):
        open1, open2, closed = make_store("본점"), make_store("강남점"), make_store("수원점", is_open=False)
        cake = make_category("케이크", "cake", 1)
        make_product("영업 3+4 휴업 10", cake, stocks=[(open1, 3), (open2, 4), (closed, 10)])
        make_product("휴업에만 5", cake, stocks=[(closed, 5)])
        got = {name: row["stock"] for name, row in by_name(list_rows(self.client)).items()}
        self.assertEqual(got, {"영업 3+4 휴업 10": "7개", "휴업에만 5": "품절"}, "영업 3+4 + 휴업 10 → 7개, 휴업에만 5 → 품절")

    # 별점은 숨김 리뷰를 뺀 평균과 리뷰 수로 보이고, 없으면 「리뷰 없음」이다
    def test_r5_average_without_hidden_reviews_and_count(self):
        cake = make_category("케이크", "cake", 1)
        cases = {
            "보이는 4·4·5·4 + 숨김 1": ([4, 4, 5, 4, (1, True)], "4.3 (4)"),  # 17/4 = 4.25 → 4.3 (학교식 반올림)
            "리뷰 0개": ([], "리뷰 없음"),
            "숨김만 1개": ([(1, True)], "리뷰 없음"),
            "리뷰 1개(5점)": ([5], "5.0 (1)"),
            "4·4·5": ([4, 4, 5], "4.3 (3)"),  # 13/3 = 4.33… → 4.3 (올림 방식이면 4.4)
            "4·4·4·4·5": ([4, 4, 4, 4, 5], "4.2 (5)"),  # 21/5 = 4.2 딱 떨어진다
        }
        for name, (reviews, _) in cases.items():
            make_product(name, cake, reviews=reviews)
        got = {name: row["rating"] for name, row in by_name(list_rows(self.client)).items()}
        self.assertEqual(got, {name: want for name, (_, want) in cases.items()}, "별점 = 숨김 뺀 평균(소수 첫째 자리)과 리뷰 수")

    # 상품명을 누르면 그 상품의 상세 화면으로 간다
    def test_r6_name_links_to_its_detail_page(self):
        cake = make_category("케이크", "cake", 1)
        make_product("딸기 케이크", cake, slug="cake-001")
        make_product("초코 케이크", cake, slug="cake-002")
        rows = by_name(list_rows(self.client))
        self.assertEqual(
            (rows["딸기 케이크"]["href"], rows["초코 케이크"]["href"]),
            ("/products/cake-001/", "/products/cake-002/"),
            "slug가 cake-001이면 /products/cake-001/",
        )
        response = self.client.get(rows["딸기 케이크"]["href"])
        self.assertEqual(response.status_code, 200, "링크를 열면 상세 화면")
        self.assertContains(response, "딸기 케이크")

    # 재고 · 리뷰를 바꾸면 다음 요청에 바로 보인다
    def test_r7_stock_and_review_change_visible_on_next_request(self):
        open1, open2 = make_store("본점"), make_store("강남점")
        product = make_product("식빵", make_category("식빵", "bread", 1), stocks=[(open1, 3), (open2, 4)], reviews=[4, 4])
        before = by_name(list_rows(self.client))["식빵"]
        self.assertEqual((before["stock"], before["rating"]), ("7개", "4.0 (2)"), "바꾸기 전: 3+4 → 7개, 4·4 → 4.0 (2)")
        Stock.objects.filter(product=product, store=open1).update(quantity=8)
        Review.objects.create(product=product, rating=5)
        after = by_name(list_rows(self.client))["식빵"]
        self.assertEqual((after["stock"], after["rating"]), ("12개", "4.3 (3)"), "바꾼 뒤 새로 고침: 8+4 → 12개, 4·4·5 → 4.3 (3)")

    # 종류 선택으로 거르기와 없는 종류 404
    def test_c1_category_filter_and_unknown_category_404(self):
        cake = make_category("케이크", "cake", 1)
        bread = make_category("식빵", "bread", 2)
        make_product("딸기 케이크", cake)
        make_product("초코 케이크", cake)
        make_product("우유 식빵", bread)
        got = names(list_rows(self.client, "/products/?category=cake"))
        self.assertEqual(got, ["딸기 케이크", "초코 케이크"], "?category=cake → 케이크 2줄만")
        self.assertEqual(self.client.get("/products/?category=nothing").status_code, 404, "없는 종류 → 404")

    # 상품 목록의 종류 이름 칸과 위쪽 「N개」 줄 수
    def test_c2_category_column_and_row_count_line(self):
        cake = make_category("케이크", "cake", 1)
        bread = make_category("식빵", "bread", 2)
        make_product("딸기 케이크", cake)
        make_product("우유 식빵", bread)
        make_product("단팥 식빵", bread)
        make_product("중지 식빵", bread, is_active=False)
        response = self.client.get("/products/")
        rows = by_name(read_rows(response.content))
        self.assertEqual(
            (rows["딸기 케이크"]["category"], rows["우유 식빵"]["category"]), ("케이크", "식빵"), "종류 칸 = 그 상품의 종류 이름"
        )
        self.assertEqual(ROW_COUNT.search(response.content.decode("utf-8")).group(1), "3개", "판매 중 3개 + 중지 1개 → 위쪽 3개")

    # 상품 상세의 별점도 목록과 같게 보인다
    def test_c3_detail_rating_matches_list(self):
        cake = make_category("케이크", "cake", 1)
        cases = {
            "보이는 4·4·5·4 + 숨김 1": ([4, 4, 5, 4, (1, True)], "4.3 (4)"),
            "리뷰 0개": ([], "리뷰 없음"),
            "리뷰 1개(5점)": ([5], "5.0 (1)"),
        }
        products = {name: make_product(name, cake, reviews=reviews) for name, (reviews, _) in cases.items()}
        listed = by_name(list_rows(self.client))
        for name, (_, want) in cases.items():
            self.assertEqual(detail_rating(self.client, products[name].slug), want, f"상세 별점({name}) = {want}")
            self.assertEqual(listed[name]["rating"], want, f"목록 별점({name}) = {want}")

    # 재고 행과 리뷰 행이 함께 있는 상품의 합이 부풀지 않는 것
    def test_c4_stock_and_rating_not_inflated_when_both_exist(self):
        open1, open2 = make_store("본점"), make_store("강남점")
        cake = make_category("케이크", "cake", 1)
        make_product("재고·리뷰 함께", cake, stocks=[(open1, 3), (open2, 4)], reviews=[4, 4, 5, 4, (1, True)])
        row = by_name(list_rows(self.client))["재고·리뷰 함께"]
        self.assertEqual(
            (row["stock"], row["rating"]), ("7개", "4.3 (4)"), "재고 3+4 → 7개(리뷰 5개를 곱하지 않는다), 리뷰 수 4개(재고 행 수를 곱하지 않는다)"
        )
