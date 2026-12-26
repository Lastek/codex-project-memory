from shop import domain
from .store import load_prices


def invoice_total():
    return domain.total(load_prices())
