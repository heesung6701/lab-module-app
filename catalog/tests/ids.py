"""ID 검사의 공통 로직: notes/FEATURE_MAP.md의 ID 형식 · 중복, 매핑과 테스트 주석의 어긋남을 찾는다.

test_2_ids.py · test_3_ids.py가 도메인만 달리해 부른다. 검사만 하고 아무것도 고치지 않는다.
"""

import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
MAP_PATH = ROOT / "notes" / "FEATURE_MAP.md"

DOMAINS = "CATALOG|PRICING|PICKUP|COMMON"
F_RE = re.compile(rf"^F-({DOMAINS})-(\d{{3}})$")
T_RE = re.compile(rf"^T-({DOMAINS})-(\d{{3}})-(FUNC|REG|INT|PERF)-(\d{{3}})$")
TEST_ITEM_RE = re.compile(r"^(\S+) → (test_\w+)$")
T_IN_TEXT = re.compile(r"T-[A-Z]+-\d{3}-[A-Z]+-\d{3}")
F_IN_TEXT = re.compile(r"F-[A-Z]+-\d{3}")
DEF_RE = re.compile(r"^\s*def (test_\w+)\(")
LEGACY_PREFIX = "test_1_"  # 문제 1 테스트는 베이스라인 뒤라 주석에 ID가 없다


def parse_map(text):
    """표의 행을 읽는다: [{id, code, tests: [칸 안 항목], line}]. 머리 · 구분선은 건너뛴다."""
    rows = []
    for number, line in enumerate(text.splitlines(), 1):
        if not line.startswith("|"):
            continue
        cells = [c.strip() for c in line.strip().strip("|").split("|")]
        if len(cells) < 5 or cells[0] == "기능 ID" or set(cells[0]) <= set("-: "):
            continue
        items = [t.strip() for t in cells[3].split("<br>") if t.strip() not in ("", "-", "—")]
        code = [c.strip().strip("`") for c in cells[2].split("<br>") if c.strip()]
        rows.append({"id": cells[0], "code": code, "tests": items, "line": number})
    return rows


def scan_tests(sources):
    """{경로: 소스} → [{path, name, ids}] — 테스트 함수 바로 위 주석 줄에서 ID를 읽는다."""
    found = []
    for path, source in sources.items():
        lines = source.splitlines()
        for i, line in enumerate(lines):
            match = DEF_RE.match(line)
            if not match:
                continue
            comment, j = [], i - 1
            while j >= 0 and lines[j].strip().startswith("#"):
                comment.append(lines[j])
                j -= 1
            text = "\n".join(comment)
            found.append({"path": path, "name": match.group(1), "tids": T_IN_TEXT.findall(text), "fids": F_IN_TEXT.findall(text)})
    return found


def check(map_text, sources, domains, root=ROOT):
    """어긋나는 곳을 문장 목록으로 돌려준다. 빈 목록이면 이상 없음. domains = 검사할 DOMAIN 이름들."""
    errors, seen_f, seen_t = [], {}, {}
    tests = scan_tests(sources)
    rows = []
    for row in parse_map(map_text):
        match = F_RE.match(row["id"])
        if not match:
            errors.append(f"{row['line']}번째 줄: 기능 ID 형식이 아니다 「{row['id']}」(F-DOMAIN-NNN)")
            continue
        if match.group(1) in domains:
            rows.append((row, match))

    for row, match in rows:
        where = f"{row['id']}({row['line']}번째 줄)"
        if row["id"] in seen_f:
            errors.append(f"{where}: 기능 ID가 {seen_f[row['id']]}번째 줄과 겹친다")
        seen_f[row["id"]] = row["line"]
        for code in row["code"]:
            path = code.replace("(공용)", "").strip().split(":")[0]
            if not (root / path).exists():
                errors.append(f"{where}: 코드 파일이 없다 「{path}」")
        for item in row["tests"]:
            parsed = TEST_ITEM_RE.match(item)
            if not parsed:
                errors.append(f"{where}: 테스트 칸 항목이 「ID → 이름」 꼴이 아니다 「{item}」")
                continue
            tid, name = parsed.groups()
            t_match = T_RE.match(tid)
            if not t_match:
                errors.append(f"{where}: 테스트 ID 형식이 아니다 「{tid}」(T-DOMAIN-NNN-TYPE-NNN)")
                continue
            if t_match.group(1) != match.group(1) or t_match.group(2) != match.group(2):
                errors.append(f"{where}: 테스트 ID 「{tid}」의 DOMAIN · 기능 번호가 기능 ID와 다르다")
            if tid in seen_t:
                errors.append(f"{where}: 테스트 ID 「{tid}」가 {seen_t[tid]}번째 줄과 겹친다")
            seen_t[tid] = row["line"]
            same = [t for t in tests if t["name"] == name]
            if not same:
                errors.append(f"{where}: 테스트 「{name}」을 찾을 수 없다")
                continue
            for t in same:
                if Path(t["path"]).name.startswith(LEGACY_PREFIX):
                    continue
                if tid not in t["tids"]:
                    errors.append(f"{where}: 테스트 「{name}」 위 주석에 「{tid}」가 없다(주석 ID: {t['tids'] or '없음'})")

    # 반대 방향: 주석의 ID가 매핑에 있어야 하고, 주석끼리 겹치면 안 된다
    comment_seen = {}
    for t in tests:
        for tid in t["tids"]:
            m = T_RE.match(tid)
            if not m or m.group(1) not in domains:
                continue
            if tid in comment_seen:
                errors.append(f"테스트 주석 ID 「{tid}」가 「{comment_seen[tid]}」와 「{t['name']}」에서 겹친다")
            comment_seen[tid] = t["name"]
            if tid not in seen_t:
                errors.append(f"테스트 「{t['name']}」의 주석 ID 「{tid}」가 매핑에 없다")
    return errors


def load_sources(root=ROOT):
    return {str(p): p.read_text(encoding="utf-8") for p in sorted(root.glob("*/tests/test_*.py"))}


def check_repo(domains):
    """실제 매핑 파일과 저장소의 테스트 파일을 검사한다."""
    return check(MAP_PATH.read_text(encoding="utf-8"), load_sources(), domains)
