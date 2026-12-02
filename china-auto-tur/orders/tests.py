from decimal import Decimal

from django.test import TestCase

from calc.models import Currency
from catalog.models import Brand, Car, Option, Trim
from orders.models import Order
from orders.views import _extract_budget_cny, _pick_car


class OrderMatchingTests(TestCase):
    def setUp(self):
        Currency.objects.create(code="CNY", rate=Decimal("12.4000"))
        self.zeekr = Brand.objects.create(name="Zeekr")
        self.chery = Brand.objects.create(name="Chery")
        self.li = Brand.objects.create(name="Li_Auto")

        self.z001 = Car.objects.create(
            brand=self.zeekr, name="Zeekr-001", year=2024, engine="electric",
            power=544, range_km=650, price_cny=Decimal("260000"), slug="zeekr-001",
        )
        self.z007 = Car.objects.create(
            brand=self.zeekr, name="Zeekr-007", year=2024, engine="electric",
            power=422, range_km=688, price_cny=Decimal("220000"), slug="zeekr-007",
        )
        self.tiggo4 = Car.objects.create(
            brand=self.chery, name="Chery Tiggo 4", year=2023, engine="petrol",
            power=147, range_km=500, price_cny=Decimal("120000"), slug="chery-tiggo-4",
        )
        self.tiggo8 = Car.objects.create(
            brand=self.chery, name="Chery Tiggo 8", year=2024, engine="petrol",
            power=197, range_km=550, price_cny=Decimal("170000"), slug="chery-tiggo-8",
        )
        self.li7 = Car.objects.create(
            brand=self.li, name="Li L7", year=2024, engine="hybrid",
            power=449, range_km=1100, price_cny=Decimal("310000"), slug="li-l7",
        )
        Trim.objects.create(car=self.z007, name="Comfort", extra_cny=Decimal("15000"))
        Trim.objects.create(car=self.z007, name="Prestige", extra_cny=Decimal("45000"))
        Option.objects.create(name="Зимний пакет", price_cny=Decimal("12000"))
        Option.objects.create(name="Тонировка", price_cny=Decimal("6000"))

    def test_extract_budget_rub_and_cny(self):
        self.assertEqual(_extract_budget_cny("до 3 млн руб"), int(3_000_000 / 12.4))
        self.assertEqual(_extract_budget_cny("250 тыс юаней"), 250000)

    def test_pick_car_handles_hyphens_and_models(self):
        self.assertEqual(_pick_car("Zeekr", "нужен 007 до 3 млн"), self.z007)
        self.assertEqual(_pick_car("Чери", "тигго 8 2024 года"), self.tiggo8)
        self.assertEqual(_pick_car("", "гибрид от 400 л.с. до 4 млн руб"), self.li7)
        self.assertIsNone(_pick_car("", "просто перезвоните"))

    def test_quick_applies_trim_and_options_from_comment(self):
        resp = self.client.post(
            "/quick/",
            {
                "name": "Иван",
                "phone": "+7 (999) 111-22-33",
                "brand": "Zeekr",
                "comment": "007 до 3 млн, комплектация престиж, зимний пакет, без тонировки",
                "consent": "on",
            },
        )
        self.assertEqual(resp.status_code, 200)
        data = resp.json()
        self.assertTrue(data["ok"])
        order = Order.objects.first()
        self.assertEqual(order.car, self.z007)
        self.assertEqual(order.trim.name, "Prestige")
        self.assertEqual(list(order.options.values_list("name", flat=True)), ["Зимний пакет"])
        self.assertEqual(order.total_cny, Decimal("277000"))
