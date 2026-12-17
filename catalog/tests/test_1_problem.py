"""문제 1 재현 테스트 — 목록을 여는 쿼리 수가 상품 수에 따라 늘어나는 문제 (고치기 전에는 실패가 정상, 고친 뒤 통과)."""

from django.db import connection
from django.test import TestCase
from django.test.utils import CaptureQueriesContext

from catalog.tests.factories import make_products

QUERY_LIMIT = 8  # 고치면 5~6개로 고정된다(harness/CONTRACT-1.md 재현 테스트 G1)


def queries_for_list(client):
    with CaptureQueriesContext(connection) as captured:
        response = client.get("/products/")
    assert response.status_code == 200
    return len(captured.captured_queries)


class ListQueryCountTests(TestCase):
    # 목록을 여는 쿼리 수가 상품 수와 무관하다
    def test_g1_query_count_does_not_grow_with_products(self):
        make_products(5)
        small = queries_for_list(self.client)
        make_products(20)  # 모두 25개
        large = queries_for_list(self.client)
        self.assertEqual(
            large - small,
            0,
            f"상품 5개 → 쿼리 {small}개, 상품 25개 → 쿼리 {large}개({large - small}개 증가)",
        )
        self.assertLessEqual(large, QUERY_LIMIT, f"상품 25개 → 쿼리 {large}개(기준 {QUERY_LIMIT}개 이하)")
