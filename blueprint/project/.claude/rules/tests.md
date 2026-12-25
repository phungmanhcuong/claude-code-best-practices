---
paths:
  - "tests/**"
---
# Tests
- One behaviour in each test; the name says the rule: `test_a_discount_is_never_larger_than_the_price`.
- Test each limit on both sides: 9 and 10 items, not 5 and 50.
- When a test and the request disagree, the request decides. Say so; do not bend the code or drop the test.
