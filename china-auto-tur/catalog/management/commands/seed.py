# наполнение: бренды и машины из реальных фото, ставки, опции, статьи, пользователи
from pathlib import Path

from blog.models import Article
from calc.models import Currency, Customs, Fee
from django.conf import settings
from django.contrib.auth.models import Group, User
from django.core.management.base import BaseCommand
from orders.models import Option, Order

from catalog.models import Brand, Car, Purchase, Trim

# приоритет расширений: если у модели несколько файлов, берётся верхний в списке
EXT_PRIORITY = (".webp", ".avif", ".jpg", ".jpeg", ".png")
EXT = set(EXT_PRIORITY)


def _norm(text):
    """Оставляет только буквы и цифры в нижнем регистре для сравнения имён."""
    return "".join(ch for ch in (text or "").lower() if ch.isalnum())


class Command(BaseCommand):
    help = "Наполняет базу, фото берёт из static/img/cars"

    def handle(self, *args, **options):
        static = Path(settings.BASE_DIR) / "static"
        cars_dir = static / "img" / "cars"
        made = updated = deleted = dup_files = 0

        # индекс актуальных файлов: одна модель (папка + имя файла) = один файл лучшего расширения
        disk_index = {}
        for folder in sorted(p for p in cars_dir.iterdir() if p.is_dir()):
            per_stem = {}
            for f in sorted(folder.iterdir()):
                if not f.is_file() or f.suffix.lower() not in EXT:
                    continue
                key = _norm(f.stem)
                old = per_stem.get(key)
                if old is None:
                    per_stem[key] = f
                else:
                    dup_files += 1
                    if EXT_PRIORITY.index(f.suffix.lower()) < EXT_PRIORITY.index(
                        old.suffix.lower()
                    ):
                        per_stem[key] = f
            for key, f in per_stem.items():
                disk_index[(_norm(folder.name), key)] = f

        # создание машин: одна запись на модель, чтобы дубли файлов не плодили карточки
        for i, folder in enumerate(sorted(p for p in cars_dir.iterdir() if p.is_dir())):
            files = [
                f
                for (b, _k), f in sorted(disk_index.items())
                if b == _norm(folder.name)
            ]
            if not files:
                continue
            brand, _ = Brand.objects.get_or_create(name=folder.name)
            for j, f in enumerate(files):
                rel_photo = f.relative_to(static).as_posix()
                slug = f"{folder.name}-{f.stem}".lower().replace(" ", "-")[:160]
                existing = Car.objects.filter(slug=slug).first()
                if existing:
                    if existing.photo != rel_photo:
                        existing.photo = rel_photo
                        existing.save(update_fields=["photo"])
                        updated += 1
                    continue
                car = Car.objects.create(
                    brand=brand,
                    name=f.stem,
                    year=2024 - (j % 3),
                    engine="electric" if j % 3 else "hybrid",
                    power=200 + j * 60,
                    range_km=500 + j * 70,
                    accel=f"{4 + j * 0.4:.1f} с",
                    price_cny=200000 + i * 5000 + j * 20000,
                    photo=rel_photo,
                    slug=slug,
                    description="Авто из Китая под ключ: проверка байером, доставка 30+ дней, гарантия 2 года.",
                )
                Trim.objects.create(car=car, name="Comfort", extra_cny=15000)
                Trim.objects.create(car=car, name="Prestige", extra_cny=45000)
                made += 1

        # ремонт старых путей после сжатия и очисток, выдача фото машинам без файла
        for car in Car.objects.select_related("brand").all():
            if car.photo and (static / car.photo).exists():
                continue
            new_file = disk_index.get((_norm(car.brand.name), _norm(car.name)))
            if new_file is None and car.photo:
                new_file = disk_index.get(
                    (_norm(car.brand.name), _norm(Path(car.photo).stem))
                )
            if new_file is None:
                continue
            new_photo = new_file.relative_to(static).as_posix()
            dup = Car.objects.filter(photo=new_photo).exclude(pk=car.pk).first()
            if dup is not None:
                if _norm(dup.name) == _norm(new_file.stem):
                    # дубль совпадает с файлом по имени лучше: убираем текущую машину, если не связана
                    if not car.orders.exists() and not car.purchases.exists():
                        car.delete()
                        deleted += 1
                    continue
                # иначе убираем старый дубль, если не связан, и отдаём фото текущей машине
                if not dup.orders.exists() and not dup.purchases.exists():
                    dup.delete()
                    deleted += 1
                else:
                    continue
            car.photo = new_photo
            car.save(update_fields=["photo"])
            updated += 1

        if not Car.objects.exists():
            brand, _ = Brand.objects.get_or_create(name="Zeekr")
            Car.objects.create(
                brand=brand, name="001", slug="zeekr-001", price_cny=250000
            )
            made += 1

        for name, price in [
            ("Зимний пакет", 12000),
            ("Ковры премиум", 4000),
            ("Тонировка", 6000),
            ("Сигнализация", 9000),
        ]:
            Option.objects.get_or_create(name=name, defaults={"price_cny": price})

        Currency.objects.get_or_create(code="CNY", defaults={"rate": "12.4000"})

        for engine in ("electric", "hybrid", "petrol"):
            for age, excise, util in (
                ("new", 0 if engine == "electric" else 60, 3400),
                ("used3_5", 0 if engine == "electric" else 120, 5200),
                ("used5", 0 if engine == "electric" else 200, 5200),
            ):
                Customs.objects.get_or_create(
                    engine=engine,
                    age=age,
                    defaults={"duty": 15, "excise": excise, "vat": 20, "util": util},
                )

        for name, amount in [
            ("Логистика до Москвы", 180000),
            ("Таможенное оформление", 60000),
            ("Комиссия компании", 90000),
        ]:
            Fee.objects.get_or_create(name=name, defaults={"amount": amount})

        Article.objects.get_or_create(
            slug="poshlina-2026",
            defaults={
                "title": "Как рассчитать пошлину на авто из Китая в 2026 году",
                "lead": "Пошлина, акциз, НДС и утильсбор по шагам, с примером.",
                "body": "<p>Цена в Китае — половина бюджета.</p>"
                '<h2 id="parts">Из чего состоит платёж</h2>'
                "<p>Пошлина от стоимости, акциз от мощности, НДС от суммы, утильсбор по категории.</p>"
                '<div class="note">Ставки меняются: расчёт фиксируется в договоре.</div>'
                '<h2 id="where">Готовый расчёт</h2>'
                '<p>Откройте <a href="/catalog/">каталог автомобилей из Китая</a>.</p>',
            },
        )
        Article.objects.get_or_create(
            slug="proverka-pered-otpravkoy",
            defaults={
                "title": "Как мы проверяем авто перед отправкой",
                "lead": "Чек-лист байера: кузов, салон, пробег, документы.",
                "body": "<p>Каждую машину до выкупа осматривает байер.</p>"
                '<h2 id="body">Кузов</h2><p>Толщиномер, зазоры, маркировка стёкол.</p>'
                '<h2 id="docs">Документы</h2><p>VIN, сервисная история, экспорт.</p>'
                '<div class="note">Нет осмотра — нет покупки.</div>',
            },
        )

        # менеджер: видит все заявки и меняет статусы
        group, _ = Group.objects.get_or_create(name="managers")
        if not User.objects.filter(username="manager").exists():
            m = User.objects.create_user("manager", password="manager12345")
            m.groups.add(group)

        # клиент: видит только свои заявки
        if not User.objects.filter(username="client").exists():
            u = User.objects.create_user("client", password="client12345")
            car = Car.objects.first()
            if car:
                Order.objects.create(
                    car=car,
                    user=u,
                    name="Клиент",
                    phone="+79000000000",
                    total_cny=car.price_cny,
                )

        # байер: кабинет закупок, плюс одна демо-закупка для проверки
        buyers, _ = Group.objects.get_or_create(name="buyers")
        if not User.objects.filter(username="buyer").exists():
            b = User.objects.create_user("buyer", password="buyer12345")
            b.groups.add(buyers)
            first_car = Car.objects.first()
            if first_car:
                Purchase.objects.create(
                    car=first_car,
                    buyer=b,
                    status="found",
                    note="Демо-закупка для проверки кабинета байера.",
                )

        total_files = sum(
            1 for p in cars_dir.rglob("*") if p.is_file() and p.suffix.lower() in EXT
        )
        self.stdout.write(
            self.style.SUCCESS(
                f"Готово: добавлено {made}, обновлено фото {updated}, удалено {deleted}, "
                f"всего машин {Car.objects.count()}"
            )
        )
        self.stdout.write(
            f"Файлов картинок на диске: {total_files}, из них дубликаты одних моделей: {dup_files}, "
            f"уникальных моделей: {total_files - dup_files}"
        )
