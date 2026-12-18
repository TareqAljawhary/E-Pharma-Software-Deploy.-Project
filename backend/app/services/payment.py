"""Simulated card checks. No real payment gateway: we only check the card details look valid.

We never store the card number or CVV, only the brand and the last 4 digits.
Test cards: 4242 4242 4242 4242 (Visa), 5555 5555 5555 4444 (Mastercard), 9792 0000 0000 0001 (Troy).
"""
import re
from datetime import date

DECLINED_TEST_CARD = "4000000000000002"  # use it to demo a declined payment


def digits_only(number: str) -> str:
    return re.sub(r"[\s-]", "", number or "")


def luhn_ok(number: str) -> bool:
    """The Luhn checksum that every real card number passes."""
    total = 0
    for i, ch in enumerate(reversed(number)):
        d = int(ch)
        if i % 2 == 1:
            d *= 2
            if d > 9:
                d -= 9
        total += d
    return total % 10 == 0


def card_brand(number: str) -> str:
    if number.startswith("9792"):
        return "Troy"  # Türkiye's national card scheme
    if number.startswith("4"):
        return "Visa"
    if number[:2] in {"51", "52", "53", "54", "55"} or 2221 <= int(number[:4] or 0) <= 2720:
        return "Mastercard"
    if number[:2] in {"34", "37"}:
        return "Amex"
    return "Card"


def check_number(number: str) -> str:
    n = digits_only(number)
    if not n.isdigit() or not 13 <= len(n) <= 19 or not luhn_ok(n):
        raise ValueError("Card number is not valid")
    return n


def check_expiry(month: int, year: int, today: date | None = None) -> None:
    today = today or date.today()
    if year < 100:
        year += 2000
    if not 1 <= month <= 12:
        raise ValueError("Expiry month must be 1-12")
    if (year, month) < (today.year, today.month):
        raise ValueError("The card has expired")
    if year > today.year + 20:
        raise ValueError("Expiry year is not valid")
