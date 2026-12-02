from decimal import Decimal

from django.test import TestCase

from calc.models import Currency, Customs, Fee
from calc.services import credit, rub, turnkey


class CalcServicesTests(TestCase):
    def setUp(self):
        self.cur = Currency.objects.create(code="CNY", rate=Decimal("12.4000"))
        self.row = Customs.objects.create(
            engine="electric", age="new", duty=Decimal("15"),
            excise=Decimal("0"), vat=Decimal("20"), util=Decimal("3400"),
        )
        self.fee = Fee.objects.create(name="Логистика", amount=Decimal("180000"))

    def test_rub_rounding(self):
        self.assertEqual(rub("10.5"), Decimal("11"))
        self.assertEqual(rub("10.4"), Decimal("10"))

    def test_turnkey_calculation(self):
        r = turnkey(Decimal("200000"), self.cur.rate, 200, self.row, [self.fee])
        self.assertEqual(r["price"], Decimal("2480000"))
        self.assertEqual(r["duty"], Decimal("372000"))
        self.assertEqual(r["vat"], Decimal("570400"))
        self.assertEqual(r["total"], Decimal("3605800"))

    def test_credit_zero_rate_and_annuity(self):
        zero = credit(Decimal("1200000"), 50, 12, 0)
        self.assertEqual(zero["down"], Decimal("600000"))
        self.assertEqual(zero["pay"], Decimal("50000"))
        self.assertEqual(zero["over"], Decimal("0"))
        self.assertEqual(zero["rows"][-1][4], Decimal("0"))

        ann = credit(Decimal("2000000"), 20, 24, 14)
        self.assertEqual(ann["rows"][-1][4], Decimal("0"))
        self.assertGreater(ann["over"], Decimal("0"))

    def test_calc_api_endpoint(self):
        resp = self.client.get("/calc/api/?price=200000&power=200&engine=electric&age=new")
        self.assertEqual(resp.status_code, 200)
        self.assertTrue(resp.json()["ok"])
