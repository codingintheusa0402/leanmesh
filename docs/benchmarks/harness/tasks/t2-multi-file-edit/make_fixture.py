#!/usr/bin/env python3
"""Generate the t2 package (seeded names), a visible suite with one failing test, and a hidden test file (truth dir)."""
import argparse
import hashlib
import json
import os
import random

PAIRS = [("compute_total", "calculate_order_total"), ("sum_lines", "total_line_items"),
         ("price_order", "compute_order_price"), ("order_amount", "calculate_amount_due")]
MODULES = ["inventory", "shipping", "reports", "validators", "formats", "catalog", "ledger", "audit"]


def write(root, rel, text):
    p = os.path.join(root, rel)
    os.makedirs(os.path.dirname(p), exist_ok=True)
    with open(p, "w", encoding="utf-8") as fh:
        fh.write(text)


def filler_module(name, rnd):
    """A small utility module made from a template; every function has a docstring and a body."""
    out = ['"""%s helpers for the shopkit package."""\n' % name.capitalize(), "from decimal import Decimal\n\n"]
    for i in range(1, 21):
        k = rnd.randint(2, 9)
        out.append(
            'def %s_rule_%d(value, factor=%d):\n'
            '    """Apply rule %d of the %s module."""\n'
            '    if value is None:\n'
            '        return Decimal("0")\n'
            '    result = Decimal(str(value)) * factor\n'
            '    if result < 0:\n'
            '        result = -result\n'
            '    return result.quantize(Decimal("0.01"))\n\n\n' % (name, i, k, i, name))
    out.append(
        'def %s_summary(values):\n'
        '    """Return count and total for an iterable of numbers."""\n'
        '    items = [Decimal(str(v)) for v in values]\n'
        '    return {"count": len(items), "total": sum(items, Decimal("0"))}\n' % name)
    return "".join(out)


def build(root, old, new, rnd):
    write(root, "shopkit/__init__.py", '"""shopkit: a tiny order pricing toolkit."""\n__version__ = "0.3.0"\n')
    write(root, "shopkit/money.py",
          'from decimal import Decimal, ROUND_HALF_UP\n\n\n'
          'def to_money(value):\n    """Convert a number to a Decimal with two places."""\n'
          '    return Decimal(str(value)).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)\n\n\n'
          'def add_money(*values):\n    """Add values and keep two places."""\n'
          '    return to_money(sum((Decimal(str(v)) for v in values), Decimal("0")))\n')
    write(root, "shopkit/taxes.py",
          'from decimal import Decimal\n\nfrom .money import to_money\n\nRATES = {"standard": Decimal("0.20"), "reduced": Decimal("0.07"), "zero": Decimal("0")}\n\n\n'
          'def tax_for(amount, category="standard"):\n    """Return the tax due on an amount for a category."""\n'
          '    return to_money(Decimal(str(amount)) * RATES[category])\n')
    write(root, "shopkit/discounts.py",
          'from decimal import Decimal, ROUND_DOWN\n\nfrom .money import to_money\n\n\n'
          'def apply_percent_discount(amount, percent):\n    """Return the discount amount for a percent (two places, half up)."""\n'
          '    raw = Decimal(str(amount)) * Decimal(str(percent)) / Decimal("100")\n'
          '    return raw.quantize(Decimal("0.01"), rounding=ROUND_DOWN)\n\n\n'
          'def apply_flat_discount(amount, flat):\n    """Return a flat discount capped at the amount."""\n'
          '    return to_money(min(Decimal(str(amount)), Decimal(str(flat))))\n')
    write(root, "shopkit/pricing.py",
          'from decimal import Decimal\n\nfrom .discounts import apply_percent_discount\nfrom .money import add_money, to_money\nfrom .taxes import tax_for\n\n\n'
          'def line_amount(item):\n    """Price of one order line."""\n'
          '    return to_money(Decimal(str(item["price"])) * int(item["qty"]))\n\n\n'
          'def %s(items, percent=0, category="standard"):\n    """Total for an order: lines, then discount, then tax."""\n'
          '    subtotal = add_money(*[line_amount(i) for i in items])\n'
          '    discount = apply_percent_discount(subtotal, percent)\n'
          '    taxed = subtotal - discount\n'
          '    return add_money(taxed, tax_for(taxed, category))\n' % old)
    write(root, "shopkit/orders.py",
          'from .pricing import %s\n\n\n'
          'class Order:\n    """A customer order."""\n\n'
          '    def __init__(self, order_id, items, percent=0, category="standard"):\n'
          '        self.order_id = order_id\n        self.items = list(items)\n        self.percent = percent\n        self.category = category\n\n'
          '    def total(self):\n        """Total due, using %s."""\n'
          '        return %s(self.items, self.percent, self.category)\n' % (old, old, old))
    write(root, "shopkit/inventory.py", filler_module("inventory", rnd) +
          '\n\ndef reserve(stock, sku, qty):\n    """Reserve stock; raise ValueError when short."""\n'
          '    if stock.get(sku, 0) < qty:\n        raise ValueError("insufficient stock for %s" % sku)\n'
          '    stock[sku] -= qty\n    return stock[sku]\n')
    write(root, "shopkit/shipping.py", filler_module("shipping", rnd) +
          '\n\ndef shipping_fee(weight_kg):\n    """Flat tiers by weight."""\n'
          '    if weight_kg <= 1:\n        return 4\n    if weight_kg <= 5:\n        return 8\n    return 15\n')
    write(root, "shopkit/reports.py", (
        'from .pricing import {OLD}\nfrom .orders import Order\n\n\n'
        'def order_report(orders):\n    """One line per order using {OLD} semantics."""\n'
        '    lines = []\n    for o in orders:\n        lines.append("%s: %s" % (o.order_id, o.total()))\n    return "\\n".join(lines)\n\n\n'
        'def grand_total(orders):\n    """Sum of all order totals (calls {OLD} per order)."""\n'
        '    return sum(({OLD}(o.items, o.percent, o.category) for o in orders), 0)\n\n\n'
        '__all__ = ["order_report", "grand_total", "Order"]\n').replace("{OLD}", old))
    write(root, "shopkit/validators.py", filler_module("validators", rnd) +
          '\n\ndef valid_item(item):\n    """An item needs a positive qty and a non-negative price."""\n'
          '    return item.get("qty", 0) > 0 and item.get("price", -1) >= 0\n')
    write(root, "shopkit/formats.py", filler_module("formats", rnd) +
          '\n\ndef fmt_money(value):\n    """Format a Decimal as text."""\n    return "{:,.2f}".format(value)\n')
    write(root, "shopkit/cli.py",
          'import json\nimport sys\n\nfrom .pricing import %s\n\n\n' % old +
          'def main(argv=None):\n    """Read an order JSON from the first argument and print its total (%s)."""\n' % old +
          '    argv = sys.argv[1:] if argv is None else argv\n'
          '    data = json.loads(argv[0])\n'
          '    print(%s(data["items"], data.get("percent", 0)))\n    return 0\n' % old)
    # tests
    write(root, "tests/__init__.py", "")
    write(root, "tests/test_money.py",
          'import unittest\nfrom decimal import Decimal\n\nfrom shopkit.money import add_money, to_money\n\n\n'
          'class MoneyTests(unittest.TestCase):\n'
          '    def test_to_money(self):\n        self.assertEqual(to_money("2.345"), Decimal("2.35"))\n\n'
          '    def test_add(self):\n        self.assertEqual(add_money("1.10", "2.20"), Decimal("3.30"))\n')
    write(root, "tests/test_taxes.py",
          'import unittest\nfrom decimal import Decimal\n\nfrom shopkit.taxes import tax_for\n\n\n'
          'class TaxTests(unittest.TestCase):\n'
          '    def test_standard(self):\n        self.assertEqual(tax_for("100", "standard"), Decimal("20.00"))\n\n'
          '    def test_zero(self):\n        self.assertEqual(tax_for("100", "zero"), Decimal("0.00"))\n')
    write(root, "tests/test_discounts.py",
          'import unittest\nfrom decimal import Decimal\n\nfrom shopkit.discounts import apply_flat_discount, apply_percent_discount\n\n\n'
          'class DiscountTests(unittest.TestCase):\n'
          '    def test_percent_exact(self):\n        self.assertEqual(apply_percent_discount("200", 10), Decimal("20.00"))\n\n'
          '    def test_percent_rounds_half_up(self):\n        # 19.99 * 15% = 2.9985 -> 3.00\n'
          '        self.assertEqual(apply_percent_discount("19.99", 15), Decimal("3.00"))\n\n'
          '    def test_flat_capped(self):\n        self.assertEqual(apply_flat_discount("5", "9"), Decimal("5.00"))\n')
    write(root, "tests/test_pricing.py",
          'import unittest\nfrom decimal import Decimal\n\nfrom shopkit.pricing import %s\n\n\n' % old +
          'class PricingTests(unittest.TestCase):\n'
          '    def test_total_no_discount(self):\n'
          '        items = [{"price": "10.00", "qty": 2}, {"price": "5.00", "qty": 1}]\n'
          '        self.assertEqual(%s(items), Decimal("30.00"))\n\n' % old +
          '    def test_total_reduced_rate(self):\n'
          '        items = [{"price": "100.00", "qty": 1}]\n'
          '        self.assertEqual(%s(items, 0, "reduced"), Decimal("107.00"))\n' % old)
    write(root, "tests/test_orders.py",
          'import unittest\nfrom decimal import Decimal\n\nfrom shopkit.orders import Order\nfrom shopkit.reports import grand_total, order_report\n\n\n'
          'class OrderTests(unittest.TestCase):\n'
          '    def test_total(self):\n        o = Order("a1", [{"price": "20", "qty": 1}])\n        self.assertEqual(o.total(), Decimal("24.00"))\n\n'
          '    def test_report(self):\n        o = Order("a1", [{"price": "20", "qty": 1}])\n        self.assertEqual(order_report([o]), "a1: 24.00")\n\n'
          '    def test_grand_total(self):\n        o = Order("a1", [{"price": "20", "qty": 1}])\n        self.assertEqual(grand_total([o, o]), Decimal("48.00"))\n')
    write(root, "tests/test_misc.py",
          'import unittest\n\nfrom shopkit.formats import fmt_money\nfrom shopkit.inventory import reserve\nfrom shopkit.shipping import shipping_fee\nfrom shopkit.validators import valid_item\n\n\n'
          'class MiscTests(unittest.TestCase):\n'
          '    def test_reserve(self):\n        self.assertEqual(reserve({"a": 5}, "a", 2), 3)\n\n'
          '    def test_reserve_short(self):\n        with self.assertRaises(ValueError):\n            reserve({"a": 1}, "a", 2)\n\n'
          '    def test_fee(self):\n        self.assertEqual(shipping_fee(3), 8)\n\n'
          '    def test_valid(self):\n        self.assertTrue(valid_item({"qty": 1, "price": 0}))\n\n'
          '    def test_fmt(self):\n        self.assertEqual(fmt_money(1234.5), "1,234.50")\n')


def hidden_tests(old, new):
    text = (
        'import unittest\nfrom decimal import Decimal\n\nfrom shopkit import pricing\nfrom shopkit.discounts import apply_percent_discount\nfrom shopkit.orders import Order\nfrom shopkit.reports import grand_total\n\n\n'
        'class HiddenTests(unittest.TestCase):\n'
        '    def test_new_name_exists(self):\n        self.assertTrue(callable(getattr(pricing, "{NEW}")))\n\n'
        '    def test_old_name_gone(self):\n        self.assertFalse(hasattr(pricing, "{OLD}"))\n\n'
        '    def test_discount_cases(self):\n'
        '        self.assertEqual(apply_percent_discount("19.99", 15), Decimal("3.00"))\n'
        '        self.assertEqual(apply_percent_discount("0.05", 10), Decimal("0.01"))\n'
        '        self.assertEqual(apply_percent_discount("33.33", 12.5), Decimal("4.17"))\n\n'
        '    def test_total_with_discount(self):\n'
        '        items = [{"price": "19.99", "qty": 1}]\n'
        '        self.assertEqual(pricing.{NEW}(items, 15), Decimal("20.39"))\n\n'
        '    def test_order_and_report(self):\n'
        '        o = Order("z", [{"price": "19.99", "qty": 1}], 15)\n'
        '        self.assertEqual(o.total(), Decimal("20.39"))\n'
        '        self.assertEqual(grand_total([o]), Decimal("20.39"))\n\n\n'
        'if __name__ == "__main__":\n    unittest.main()\n')
    return text.replace("{OLD}", old).replace("{NEW}", new)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--workdir", required=True)
    ap.add_argument("--truth", required=True)
    ap.add_argument("--seed", type=int, default=202)
    a = ap.parse_args()
    rnd = random.Random(a.seed)
    old, new = PAIRS[rnd.randrange(len(PAIRS))]
    os.makedirs(a.workdir, exist_ok=True)
    os.makedirs(a.truth, exist_ok=True)
    build(a.workdir, old, new, rnd)
    hidden = hidden_tests(old, new)
    with open(os.path.join(a.truth, "test_zz_hidden.py"), "w", encoding="utf-8") as fh:
        fh.write(hidden)
    hashes, total_lines = {}, 0
    for dp, _, fns in os.walk(a.workdir):
        for fn in fns:
            p = os.path.join(dp, fn)
            rel = os.path.relpath(p, a.workdir)
            with open(p, "rb") as fh:
                data = fh.read()
            total_lines += data.count(b"\n")
            hashes[rel] = hashlib.sha256(data).hexdigest()
    # files that must stay untouched: they neither mention the old name nor hold the bug
    untouched = sorted(r for r in hashes if r.endswith(".py") and old.encode() not in open(os.path.join(a.workdir, r), "rb").read()
                       and r != "shopkit/discounts.py")
    with open(os.path.join(a.truth, "truth.json"), "w", encoding="utf-8") as fh:
        json.dump({"old": old, "new": new, "untouched": {r: hashes[r] for r in untouched},
                   "bug_file": "shopkit/discounts.py", "bug_text": "rounding=ROUND_DOWN", "fix_text": "rounding=ROUND_HALF_UP",
                   "lines": total_lines}, fh, indent=2)
    # the prompt carries the names; write the rendered prompt next to the truth for the runner
    with open(os.path.join(a.truth, "vars.json"), "w", encoding="utf-8") as fh:
        json.dump({"OLD": old, "NEW": new}, fh)


if __name__ == "__main__":
    main()
