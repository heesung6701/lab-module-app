"""ID 검사 — catalog 앱 쪽 도메인(CATALOG · PRICING · COMMON). 공통 로직은 catalog/tests/ids.py.

notes/FEATURE_MAP.md의 ID 형식 · 중복, 매핑과 테스트 주석이 어긋나는 곳을 잡는다. 테스트 칸이 빈 행은 건너뛴다.
"""

from pathlib import Path
from tempfile import TemporaryDirectory

from django.test import SimpleTestCase

from catalog.tests.ids import check, check_repo

HEAD = "| 기능 ID | 기능 | 코드(파일:함수) | 테스트(ID → 이름) | 검증 기준 번호 |\n|---|---|---|---|---|\n"
SRC = {"t/tests/test_9_x.py": "# 기능: 예시 · F-PRICING-001 · T-PRICING-001-FUNC-001\ndef test_ok(self):\n    pass\n"}
DOMAINS = ("PRICING",)


def errors_for(rows, sources=SRC):
    with TemporaryDirectory() as root:
        (Path(root) / "a.py").write_text("")
        return check(HEAD + rows, sources, DOMAINS, Path(root))


class MapRepoTests(SimpleTestCase):
    def test_feature_map_matches_tests(self):
        self.assertEqual(check_repo(("CATALOG", "PRICING", "COMMON")), [])


class CheckerCatchesTests(SimpleTestCase):
    def test_good_row_passes_and_empty_test_cell_is_skipped(self):
        rows = "| F-PRICING-001 | 예시 | `a.py:f` | T-PRICING-001-FUNC-001 → test_ok | P1 |\n| F-PRICING-002 | 테스트 전 | `a.py:g` | | P2 |\n"
        self.assertEqual(errors_for(rows), [])

    def test_bad_format_is_caught(self):
        self.assertTrue(errors_for("| F-PRICING-1 | x | `a.py:f` | | P1 |\n"))
        self.assertTrue(errors_for("| F-PRICING-001 | x | `a.py:f` | T-PRICING-001-FUNC-1 → test_ok | P1 |\n"))

    def test_duplicates_are_caught(self):
        rows = "| F-PRICING-001 | a | `a.py:f` | | P1 |\n| F-PRICING-001 | b | `a.py:f` | | P2 |\n"
        self.assertTrue(any("겹친다" in e for e in errors_for(rows)))

    def test_map_and_comment_mismatch_is_caught(self):
        rows = "| F-PRICING-001 | a | `a.py:f` | T-PRICING-001-FUNC-002 → test_ok | P1 |\n"
        found = errors_for(rows)
        self.assertTrue(any("주석에" in e for e in found), found)
        self.assertTrue(any("매핑에 없다" in e for e in found), found)

    def test_missing_test_or_code_file_is_caught(self):
        rows = "| F-PRICING-001 | a | `nope.py:f` | T-PRICING-001-FUNC-001 → test_missing | P1 |\n"
        found = errors_for(rows)
        self.assertTrue(any("코드 파일이 없다" in e for e in found), found)
        self.assertTrue(any("찾을 수 없다" in e for e in found), found)
