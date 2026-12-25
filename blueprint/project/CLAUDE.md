# shop
Prices and discounts of the web shop. Python 3.10+, standard library only.

- Test: `python3 -m unittest -q`. One file: `python3 -m unittest -q tests.test_discount`.
- Money is `Decimal`, never `float`. Rounding: see the note on discounts in ~/knowledge.
- A long change starts as a file in `requests/` (copy `requests/TEMPLATE.md`), then `/long-task requests/<name>.md`.
