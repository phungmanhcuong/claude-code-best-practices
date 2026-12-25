# Discounts round half up, to the cent

Project: shop | decision | 2026-12-01

A discount of 10% on 0.25 is 0.03, not 0.02. Python's round() rounds half to even, so use Decimal with ROUND_HALF_UP.
Finance checked it: the invoice program rounds this way.
