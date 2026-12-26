from .service import invoice_total


def invoice_response():
    return {"total_cents": invoice_total()}
