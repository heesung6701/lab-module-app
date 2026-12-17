"""문제 3 회귀 테스트 — 픽업 예약의 지킬 기능 (고치기 전후 모두 통과해야 한다).

맞다고 볼 값은 업무 규칙(docs/rules-3.md)으로 계산한 값이다. 화면의 결과 문구와 저장된 수로만 확인한다.
지금 시각은 2026-12-01(화) 14:00 서울 시각으로 고정한다. 날짜는 화~토요일만 쓴다(월 · 일은 재현 테스트 C1이 맡는다).
테스트 이름의 번호(ok · rp2 … prio)는 harness/CONTRACT-3.md 「지킬 기능」 표의 번호다.
"""

from django.test import TestCase

from catalog.tests.factories import make_category, make_product
from reservations.models import DailyCapacity
from reservations.tests.flow import frozen_now, make_pickup_store, reserve, saved_counts

NOW = "2026-12-01 14:00"  # 화요일
SLUG = "walnut-campagne"
MSG_HOURS = "픽업 시각은 08:00~19:30 사이여야 합니다."
MSG_LEAD = "픽업은 지금부터 2시간 뒤부터 예약할 수 있습니다."
MSG_DAYS = "픽업은 오늘부터 7일 이내로만 예약할 수 있습니다."
MSG_QUANTITY = "한 번에 1~10개까지 예약할 수 있습니다."
MSG_OVER = "선택한 날의 예약 가능 수량을 넘었습니다(남은 수량 2개)."


class PickupFeatureTests(TestCase):
    def setUp(self):
        # 본점 08:00~20:00 월요일 휴무, 호두 깜빠뉴(하루 한도 설정 없음 = 20개)
        self.store = make_pickup_store("본점", opens=8, closes=20, closed_weekday=0)
        self.product = make_product("호두 깜빠뉴", make_category("빵", "bread", 1), slug=SLUG)

    def book(self, quantity, date, time):
        """고정된 지금(12-01 화 14:00)에 화면과 같은 값으로 예약을 보낸다."""
        with frozen_now(NOW):
            return reserve(self.client, self.store, SLUG, quantity, date, time)

    # 기능: 규칙을 모두 지킨 예약은 받고, 예약 1건과 매장 알림 1건을 저장한다 (OK) · F-PICKUP-001 · T-PICKUP-001-FUNC-001
    def test_ok_accepted_saves_reservation_and_notification(self):
        for date, time, quantity in [("2026-12-02", "11:00", 2)]:  # 정답 데이터셋 한 줄 = subTest 한 행
            with self.subTest(date=date, time=time, quantity=quantity):
                # Given: 수요일 11:00, 2개, 규칙을 모두 지킨 입력(그날 예약 0 / 한도 20)
                # When: 예약한다
                result = self.book(quantity, date, time)
                # Then: 「예약 완료」 · 예약 1건 · 알림 1건
                self.assertEqual(result["message"], "예약 완료: 확인 번호 P00001")
                self.assertEqual(saved_counts(), {"reservations": 1, "notifications": 1})

    # 기능: 픽업 시각은 영업시간 안, 마감 30분 전까지만 받는다 (RP2) · F-PICKUP-002 · T-PICKUP-002-FUNC-001
    def test_rp2_pickup_time_within_hours_until_30min_before_close(self):
        rows = [("19:30", True), ("19:31", False), ("08:00", True), ("07:59", False)]  # 정답 데이터셋 한 줄 = subTest 한 행
        accepted = 0
        for time, ok in rows:
            with self.subTest(time=time):
                # Given: 본점 08:00~20:00(마감 30분 전 = 19:30), 수요일 2개
                # When: 그 시각으로 예약한다
                result = self.book(2, "2026-12-02", time)
                accepted += ok
                # Then: 받으면 예약 완료, 아니면 영업시간 안내 · 저장하지 않는다
                if ok:
                    self.assertTrue(result["ok"], result["message"])
                else:
                    self.assertEqual(result["message"], MSG_HOURS)
                self.assertEqual(saved_counts(), {"reservations": accepted, "notifications": accepted})

    # 기능: 픽업은 지금부터 2시간 뒤부터 받는다 (RP3) · F-PICKUP-003 · T-PICKUP-003-FUNC-001
    def test_rp3_pickup_from_two_hours_later(self):
        rows = [("16:00", True), ("15:59", False)]  # 정답 데이터셋 한 줄 = subTest 한 행
        accepted = 0
        for time, ok in rows:
            with self.subTest(time=time):
                # Given: 지금 12-01(화) 14:00, 같은 날 픽업 2개
                # When: 그 시각으로 예약한다
                result = self.book(2, "2026-12-01", time)
                accepted += ok
                # Then: 정확히 2시간 뒤(16:00)는 받고 15:59는 2시간 안내로 거절한다
                if ok:
                    self.assertTrue(result["ok"], result["message"])
                else:
                    self.assertEqual(result["message"], MSG_LEAD)
                self.assertEqual(saved_counts(), {"reservations": accepted, "notifications": accepted})

    # 기능: 픽업 날짜는 오늘부터 7일 이내만 받는다 (RP4) · F-PICKUP-004 · T-PICKUP-004-FUNC-001
    def test_rp4_pickup_date_within_seven_days(self):
        rows = [("2026-12-08", True), ("2026-12-09", False)]  # 7일째(화) · 8일째(수)
        accepted = 0
        for date, ok in rows:
            with self.subTest(date=date):
                # Given: 지금 12-01, 11:00 픽업 2개
                # When: 그 날짜로 예약한다
                result = self.book(2, date, "11:00")
                accepted += ok
                # Then: 7일째는 받고 8일째는 7일 이내 안내로 거절한다
                if ok:
                    self.assertTrue(result["ok"], result["message"])
                else:
                    self.assertEqual(result["message"], MSG_DAYS)
                self.assertEqual(saved_counts(), {"reservations": accepted, "notifications": accepted})

    # 기능: 한 번에 1~10개만 받는다 (RP5) · F-PICKUP-005 · T-PICKUP-005-FUNC-001
    def test_rp5_quantity_one_to_ten_only(self):
        rows = [(1, True), (10, True), (0, False), (11, False)]  # 정답 데이터셋 한 줄 = subTest 한 행
        accepted = 0
        for quantity, ok in rows:
            with self.subTest(quantity=quantity):
                # Given: 수요일 11:00 픽업(한도 20 안)
                # When: 그 수량으로 예약한다
                result = self.book(quantity, "2026-12-02", "11:00")
                accepted += ok
                # Then: 1 · 10개는 받고 0 · 11개는 수량 안내로 거절한다
                if ok:
                    self.assertTrue(result["ok"], result["message"])
                else:
                    self.assertEqual(result["message"], MSG_QUANTITY)
                self.assertEqual(saved_counts(), {"reservations": accepted, "notifications": accepted})

    # 기능: 같은 시각에 몰린 예약이 하루 한도를 넘으면 남은 수량을 안내하고 거절한다 (RP6) · F-PICKUP-006 · T-PICKUP-006-FUNC-001
    def test_rp6_over_daily_limit_shows_remaining(self):
        rows = [("2026-12-02", 2, True), ("2026-12-03", 3, False)]  # 정답 데이터셋 한 줄 = subTest 한 행(날짜만 달라 서로 섞이지 않는다)
        DailyCapacity.objects.create(store=self.store, product=self.product, daily_limit=12)  # Given: 한도 12개
        saved = 0
        for date, quantity, ok in rows:
            with self.subTest(quantity=quantity):
                # Given: 같은 날 같은 시각(11:00)에 이미 10개
                self.assertTrue(self.book(10, date, "11:00")["ok"])
                saved += 1
                # When: 같은 시각에 quantity개를 더 예약한다
                result = self.book(quantity, date, "11:00")
                saved += ok
                # Then: 2개(10 + 2 = 12)는 받고, 3개는 남은 수량 2개 안내로 거절한다
                if ok:
                    self.assertTrue(result["ok"], result["message"])
                else:
                    self.assertEqual(result["message"], MSG_OVER)
                self.assertEqual(saved_counts(), {"reservations": saved, "notifications": saved})

    # 기능: 여러 규칙을 함께 어기면 우선순위가 가장 높은 안내 하나만 보인다 (PRIO) · F-PICKUP-007 · T-PICKUP-007-FUNC-001
    def test_prio_highest_priority_message_only(self):
        rows = [  # (수량, 날짜, 시각, 정답) — 첫 줄이 정답 데이터셋, 나머지 둘은 제약 1의 순서를 더 잡는 보충 행
            (11, "2026-12-09", "07:59", MSG_QUANTITY),  # 수량 + 8일째 + 07:59 → 수량 안내 하나만
            (2, "2026-12-09", "07:59", MSG_DAYS),  # 8일째 + 07:59 → 날짜 안내(RP4가 RP2보다 먼저)
            (2, "2026-12-01", "07:59", MSG_HOURS),  # 오늘 07:59(영업시간 밖 + 2시간 전) → 영업시간 안내(RP2가 RP3보다 먼저)
        ]
        for quantity, date, time, want in rows:
            with self.subTest(quantity=quantity, date=date, time=time):
                # Given: 여러 규칙을 함께 어기는 입력
                # When: 예약한다
                result = self.book(quantity, date, time)
                # Then: 우선순위가 가장 높은 안내 하나만 보이고 저장하지 않는다
                self.assertEqual(result["message"], want)
                self.assertEqual(saved_counts(), {"reservations": 0, "notifications": 0})
