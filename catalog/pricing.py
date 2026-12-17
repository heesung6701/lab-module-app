"""회원가 계산. 할인율을 설정에서 읽는 곳은 이 파일 하나다(업무 규칙 P2 · P4, 제약 1 · 2)."""

from django.conf import settings


def discount_rate(tier):
    """회원 등급의 할인율(%)."""
    return settings.MEMBER_DISCOUNT_RATES[tier]


def member_price(price, tier):
    """정가와 등급으로 회원가(원)를 구한다. 할인이 없으면 정가, 있으면 할인한 값에서 10원 미만을 버린다."""
    rate = discount_rate(tier)
    if not rate:
        return price
    discounted = price * (100 - rate) // 100
    return discounted - discounted % 10
