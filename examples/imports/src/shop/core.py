from decimal import Decimal


def cents(price):
    return int(Decimal(price) * 100)
