"""ID 검사 — reservations 앱 쪽 도메인(PICKUP). 공통 로직은 catalog/tests/ids.py.

notes/FEATURE_MAP.md의 ID 형식 · 중복, 매핑과 테스트 주석이 어긋나는 곳을 잡는다. 테스트 칸이 빈 행은 건너뛴다.
"""

from django.test import SimpleTestCase

from catalog.tests.ids import check_repo


class MapRepoTests(SimpleTestCase):
    def test_feature_map_matches_tests(self):
        self.assertEqual(check_repo(("PICKUP",)), [])
