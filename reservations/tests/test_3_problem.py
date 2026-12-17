"""문제 3 재현 테스트 — 휴무 요일 판단과 하루 한도 합계 (고치기 전에는 실패가 정상, 고친 뒤 통과).

맞다고 볼 값은 업무 규칙(docs/rules-3.md RP1 · RP6)으로 정한 결과다. 지금 화면의 결과를 베끼지 않는다.
지금 시각은 2026-12-01(화) 14:00 서울 시각으로 고정한다.
"""

from django.test import TestCase

from catalog.tests.factories import make_category, make_product
from reservations.models import DailyCapacity
from reservations.tests.flow import frozen_now, make_pickup_store, reserve, saved_counts

NOW = "2026-12-01 14:00"  # 화요일
SLUG = "walnut-campagne"
MSG_CLOSED = "선택한 날(월요일)은 본점 휴무일입니다."
MSG_OVER = "선택한 날의 예약 가능 수량을 넘었습니다(남은 수량 2개)."


class PickupProblemTests(TestCase):
    def setUp(self):
        # 본점 08:00~20:00 월요일 휴무, 호두 깜빠뉴
        self.store = make_pickup_store("본점", opens=8, closes=20, closed_weekday=0)
        self.product = make_product("호두 깜빠뉴", make_category("빵", "bread", 1), slug=SLUG)

    def book(self, quantity, date, time):
        with frozen_now(NOW):
            return reserve(self.client, self.store, SLUG, quantity, date, time)

    # 기능: 휴무 요일에는 거절하고, 휴무가 아닌 요일에는 받는다 (C1) · F-PICKUP-008 · T-PICKUP-008-REG-001
    def test_c1_closed_weekday_rejected_other_days_accepted(self):
        rows = [("2026-12-07", False), ("2026-12-06", True)]  # 월요일(휴무) · 일요일(휴무 아님)
        for date, ok in rows:
            with self.subTest(date=date):
                # Given: 본점은 월요일 휴무, 11:00 픽업 2개
                saved = saved_counts()["reservations"]  # 이번 예약 전에 저장된 수(앞 행의 결과가 섞이지 않게 센다)
                # When: 그 날짜로 예약한다
                result = self.book(2, date, "11:00")
                saved += ok
                # Then: 월요일은 휴무 안내로 거절하고 저장하지 않으며, 일요일은 예약 완료
                if ok:
                    self.assertTrue(result["ok"], result["message"])
                else:
                    self.assertEqual(result["message"], MSG_CLOSED)
                self.assertEqual(saved_counts(), {"reservations": saved, "notifications": saved})

    # 기능: 하루 한도는 시각이 달라도 그날 합계로 센다 (C2) · F-PICKUP-009 · T-PICKUP-009-REG-001
    def test_c2_daily_limit_counts_whole_day(self):
        # (먼저 있던 예약 날짜, 이번 날짜, 이번 수량, 받나) — 한 행마다 날짜가 달라 서로 섞이지 않는다
        rows = [
            ("2026-12-02", "2026-12-02", 3, False),  # 11:00에 10개 뒤 12:00에 3개 → 남은 수량 2개
            ("2026-12-04", "2026-12-04", 2, True),  # 11:00에 10개 뒤 12:00에 2개 → 한도를 딱 채움
            ("2026-12-05", "2026-12-03", 10, True),  # 다른 날의 예약은 세지 않는다
        ]
        DailyCapacity.objects.create(store=self.store, product=self.product, daily_limit=12)  # Given: 한도 12개
        for prior_date, date, quantity, ok in rows:
            with self.subTest(prior_date=prior_date, date=date, quantity=quantity):
                # Given: prior_date 11:00에 10개가 이미 있다
                self.assertTrue(self.book(10, prior_date, "11:00")["ok"])
                saved = saved_counts()["reservations"]  # 이번 예약 전에 저장된 수(앞 행의 결과가 섞이지 않게 센다)
                # When: date 12:00에 quantity개를 예약한다
                result = self.book(quantity, date, "12:00")
                saved += ok
                # Then: 같은 날이면 시각이 달라도 합계로 세어 3개는 남은 수량 2개 안내로 거절, 나머지는 예약 완료
                if ok:
                    self.assertTrue(result["ok"], result["message"])
                else:
                    self.assertEqual(result["message"], MSG_OVER)
                self.assertEqual(saved_counts(), {"reservations": saved, "notifications": saved})
