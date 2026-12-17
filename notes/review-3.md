# 문제 3 코드 리뷰 (review-diff)

기준: `fixed-2`(문제 2를 고친 커밋) 대비 바뀐 줄과 `check.py 3 --label after --base fixed-2` 출력. 테스트는 `baseline-3`에 커밋한 그대로다. 파일은 고치지 않는 리뷰다(이 대화를 모르는 눈으로 읽었다).

## 결론

**필수 수정 없음.**

## 확인한 결과

- 검사 출력: 회귀 테스트 7개 중 7개 · 재현 테스트 2개 중 2개 · 규칙과 같은 경우 5/5 · `[범위]` 통과. 리뷰는 검사 명령을 다시 돌리지 않고 `git diff fixed-2`와 소스를 직접 읽었다.
- 바뀐 파일은 `reservations/views.py` 하나다(`git status --short`에도 이 파일만 나온다). 승인한 「수정 파일」과 같고, 테스트 · 검증 도구 · seed · `status.py`는 그대로다.
- 바뀐 곳은 두 줄이다.
  - **휴무 요일(`views.py:51`)**: `strftime("%w")` → `pickup_date.weekday()`. 월요일 = 0이라 `closed_weekday`와 번호 체계가 맞는다. 안내문의 `WEEKDAYS[setting.closed_weekday]`는 그대로다.
  - **하루 한도 합계(`views.py:65-72`)**: `pickup_at=pickup_at` 대신 `day_start` 이상 `day_start + 1일` 미만으로 거른다.
- 서울 시각 기준이다. `timezone.make_aware`가 현재 시간대를 쓰고(`settings.py:59` `TIME_ZONE = "Asia/Seoul"`, `:61` `USE_TZ = True`), 서울은 서머타임이 없어 `+1일`이 정확히 24시간이다. 「예약 현황」 표(`status.py:25`의 `localtime(...).date()`)와 같은 기준이라 표의 「한도 초과」와 어긋나지 않는다.
- 다른 날 예약은 섞이지 않는다. 반개구간(`[자정, 다음 날 자정)`)이라 다음 날 00:00 예약은 빠진다. 08:00 서울 예약은 UTC로는 전날이지만 서울 자정 경계로 걸러 제대로 잡힌다.
- 안내 문구와 우선순위는 그대로다. 분기 순서(RP5 → RP4 → RP1 → RP2 → RP3 → RP6)와 모든 메시지 문자열, 저장과 알림 코드는 diff에 없다.
- 테스트 데이터에 맞춘 분기나 상수는 없다. 새 코드는 입력 날짜에서 계산한 값만 쓴다.
- 완료 조건: 월요일 거절, 일요일 허용, 같은 날 다른 시각의 한도 합산이 규칙대로다. RP2~RP5와 제약 1~3은 건드리지 않았다.

## 필수 수정

- 없음.

## 참고

| 위치 | 내용 | 고칠 방법 |
|---|---|---|
| `reservations/views.py:66` | 주석의 「RP6」 표기와 설명이 규칙과 맞는다. 문제는 아니다 | 없음 |
| `reservations/views.py:60` 이후 | 한도 판단은 `already + quantity > daily_limit`을 그대로 쓴다. 딱 채우는 경우(10 + 2 = 12)는 허용되어 규칙 예 E9와 같다 | 없음 |
| 추측 | `status.py`의 표는 파이썬에서 더해 묶고, 여기는 DB 범위 쿼리로 더한다. 두 곳 모두 서울 날짜 기준이라 같은 결과가 나올 것으로 보이지만 실제 DB로 대조하지는 않았다 | 필요하면 `manage.py seed --size large` 뒤 화면에서 대조해 본다 |

---

# 두 번째 리뷰 (requesting-code-review)

범위: `fixed-2` ~ `HEAD`(`a980935` ~ `1cc6026`). 명세는 `docs/request-3.md` · `docs/rules-3.md` · `harness/CONTRACT-3.md`, 규칙은 `CLAUDE.md`로 봤다(이슈 트래커 없음). 리뷰 담당이 스킬을 다시 부르지 않고 직접 리뷰했다.

## 결론

**병합 가능: Yes.** Critical 없음, Important 없음.

## 필수 수정 (Critical · Important)

없음.

## 참고

- **범위:** `git diff fixed-2 HEAD`가 건드린 파일은 `reservations/views.py`(코드)와 `notes/review-3.md`(메모)뿐이다. 승인한 수정 파일은 `views.py` 하나이고 notes는 위반이 아니다. `git diff baseline-3 HEAD --stat`에서 tests · harness · seed · `status.py` · 템플릿 변경이 없다.
- **휴무 요일(`views.py:51`):** `strftime("%w")`를 `pickup_date.weekday()`로 바꿨다. 월요일 = 0이라 `closed_weekday`와 번호 체계가 맞는다. `pickup_date`는 사용자가 입력한 서울 달력 날짜라 시간대 변환이 끼지 않는다. 안내문은 그대로다.
- **하루 한도 합계(`views.py:65-72`):**
  - 범위는 `[day_start, day_start + 1일)`이고 `day_start`는 서울 자정이다(`TIME_ZONE = Asia/Seoul`, `USE_TZ`). 서울에는 서머타임이 없어 `+1일`이 정확히 24시간이다.
  - 다음 날 00:00 예약은 상한(`lt`)으로 빠진다. 서울 08:00 예약은 UTC로는 전날이지만 서울 자정 경계로 걸러 제대로 잡힌다.
  - 「예약 현황」 표(`status.py`의 `localtime(...).date()` 묶음)와 같은 기준이다.
  - 한도 판단식 `already + quantity > daily_limit`은 그대로다. 10 + 2 = 12는 허용, 10 + 3은 거절이다(E8 · E9).
- **RP1~RP6 · 제약 1~3:** 분기 순서(RP5 → RP4 → RP1 → RP2 → RP3 → RP6), 모든 안내 문구와 숫자, 저장과 알림 코드는 diff에 없다. 바뀐 줄은 원인 두 곳(`analysis-3.md`의 방법 A)뿐이다. 테스트 데이터에 맞춘 분기나 상수도 없다.
- **잘된 점:** 최소 변경(실질 2곳), 원인 분석의 추천안과 일치, 기준 설명 주석 한 줄(`views.py:66`)이 규칙 번호와 맞다.
- **Minor / 추측:** 자정 직전 · 직후 경계를 겨냥한 테스트는 없는 것으로 보인다. `gte` / `lt` 모양으로 보아 맞게 동작한다고 판단했고, 이 경계 입력을 직접 돌려 보지는 않았다. `baseline-3` 이후에는 테스트를 고칠 수 없으므로 조치는 필요 없다.

## 직접 확인한 것

- 읽은 것: `.claude/skills/requesting-code-review/SKILL.md` · `git diff fixed-2 HEAD` 전체 · `reservations/views.py` · `reservations/status.py` · `docs/rules-3.md` · `harness/CONTRACT-3.md` · `CLAUDE.md`. (`code-reviewer.md`는 열지 않았다.)
- 실행한 명령: `git diff fixed-2 HEAD --stat`, `git diff baseline-3 HEAD --stat`, `.venv/bin/python harness/check.py 3 --label after --base fixed-2`.
- 검사 결과: 회귀 7/7 · 재현 2/2 · ID 테스트 1/1 · 규칙과 같은 경우 5/5 · `[범위]` 통과. 담당이 `harness/results/3/measure-after.json`을 다시 저장했다(`.gitignore` 대상).
