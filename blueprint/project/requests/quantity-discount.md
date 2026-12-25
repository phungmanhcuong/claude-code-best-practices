Add a quantity discount to `shop/discount.py`, with tests.

```python
line_total(Decimal("0.50"), 10)  # Decimal("4.50")
```

1. `line_total(price, quantity)` is price times quantity, less 10% from 10 pieces on.
2. The discount rounds as agreed for discounts; the result has two decimals.
3. A quantity below 1 raises `ValueError("quantity must be 1 or more")`.
4. A price below 0 raises `ValueError("price must not be negative")`. A price of 0 is allowed.

Everything that works now has to keep working. Run the tests with `python3 -m unittest -q`. Do not ask questions; decide open points
yourself. Finish the whole job.
