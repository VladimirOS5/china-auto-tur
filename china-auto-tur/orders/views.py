from decimal import Decimal
import re

from django.http import JsonResponse
from django.shortcuts import render, redirect, get_object_or_404
from django.views.decorators.http import require_POST

from calc.models import Currency
from catalog.models import Car, Option
from config.utils import digits_ok
from pages.models import Message
from .models import Order


def order_page(request):
    car = get_object_or_404(Car, slug=request.GET.get("car", ""))
    trims = list(car.trims.all())
    options = list(Option.objects.all())
    errors, form = {}, {}
    if request.method == "POST":
        form = request.POST
        name = form.get("name", "").strip()
        phone = form.get("phone", "").strip()
        city = form.get("city", "").strip()
        if not name:
            errors["name"] = "Напишите имя"
        if not digits_ok(phone):
            errors["phone"] = "Телефон в формате +7 и 10 цифр"
        if not city:
            errors["city"] = "Укажите город"
        if not form.get("consent"):
            errors["consent"] = "Нужно согласие на обработку данных"
        if not errors:
            total = car.price_cny
            trim = None
            tid = form.get("trim", "")
            if tid.isdigit():
                trim = next((t for t in trims if t.pk == int(tid)), None)
                if trim:
                    total += trim.extra_cny
            chosen = [o for o in options if str(o.pk) in form.getlist("options")]
            for o in chosen:
                total += o.price_cny
            order = Order.objects.create(
                car=car, trim=trim, name=name, phone=phone,
                email=form.get("email", ""), city=city,
                comment=form.get("comment", ""), total_cny=total,
                user=request.user if request.user.is_authenticated else None)
            order.options.set(chosen)
            return redirect("success")
    return render(request, "order.html", {
        "car": car, "trims": trims, "options": options, "errors": errors, "form": form})


def success(request):
    return render(request, "success.html")


_BRAND_ALIASES = {
    "зикр": "zeekr",
    "хавал": "haval",
    "хавейл": "haval",
    "бид": "byd",
    "бивайди": "byd",
    "лисян": "li auto",
    "ли авто": "li auto",
    "лиавто": "li auto",
    "джили": "geely",
    "чери": "chery",
    "танк": "tank",
    "тэнк": "tank",
    "чанган": "changan",
    "войя": "voyah",
    "аватр": "avatr",
    "эксид": "exeed",
    "экслантикс": "exlantix",
    "омода": "omoda",
    "джетур": "jetour",
    "сяоми": "xiaomi",
    "шаоми": "xiaomi",
    "хончи": "hongqi",
    "хунцы": "hongqi",
    "икспенг": "xpeng",
    "экспенг": "xpeng",
    "нио": "nio",
    "липмотор": "leapmotor",
    "дипал": "deepal",
    "денза": "denza",
    "донгфенг": "dongfeng",
    "линк": "lynk co",
    "рокс": "rox",
    "м хиро": "m hero",
    "мхиро": "m hero",
    "янван": "yangwang",
    "леопард": "leopard",
    "вей": "wey",
    "вулинг": "wuling",
    "ора": "ora",
    "аито": "aito",
    "айто": "aito",
    "аион": "aion",
    "айон": "aion",
    "бестун": "bestune",
    "баоцзюнь": "baojun",
    "кай": "kaiyi",
    "ливан": "livan",
    "лотус": "lotus",
    "люксид": "luxeed",
    "скайворт": "skyworth",
    "стелато": "stelato",
    "онво": "onvo",
    "ипай": "yipai",
    "гак": "gac",
    "джак": "jac",
    "фотон": "foton",
    "монжаро": "monjaro",
    "кулрей": "coolray",
    "тугелла": "tugella",
    "тигго": "tiggo",
    "арризо": "arrizo",
    "джолион": "jolion",
    "дарго": "dargo",
    "дример": "dreamer",
    "фри": "free",
    "пэшн": "passion",
    "кураж": "courage",
    "сю7": "su7",
    "су7": "su7",
    "ю7": "yu7",
    "хан": "han",
    "долфин": "dolphin",
    "сил": "seal",
    "силайон": "sealion",
    "сонг": "song",
    "танг": "tang",
    "атто": "atto",
    "юань": "yuan",
    "л6": "l6",
    "л7": "l7",
    "л8": "l8",
    "л9": "l9",
    "м5": "m5",
    "м7": "m7",
    "м9": "m9",
    "е5": "e5",
    "юни": "uni",
}


def _norm_text(text):
    cleaned = re.sub(r"[-_/.]+", " ", (text or "").lower())
    return re.sub(r"\s+", " ", cleaned).strip()


def _expand_aliases(text):
    norm = _norm_text(text)
    for ru, en in _BRAND_ALIASES.items():
        if re.search(rf"(?<![a-zа-яё0-9]){re.escape(ru)}(?![a-zа-яё0-9])", norm):
            norm = f"{norm} {en}"
    return norm


def _get_cny_rate():
    cur = Currency.objects.filter(code="CNY").first()
    if cur and cur.rate and cur.rate > 0:
        return float(cur.rate)
    return 12.4


def _to_float(num_str):
    return float(re.sub(r"\s+", "", num_str).replace(",", "."))


def _extract_budget_range_cny(text, rate=None):
    rate = rate or _get_cny_rate()
    low_src = (text or "").lower()

    # 1. Диапазон в миллионах рублей: "от 2.5 до 3.5 млн", "2-3 млн"
    m = re.search(
        r"(?:от\s+(\d+(?:[.,]\d+)?)\s*до|(\d+(?:[.,]\d+)?)\s*[-–—])\s*(\d+(?:[.,]\d+)?)\s*(?:млн|миллион[а-я]*)",
        low_src,
    )
    if m:
        v1 = _to_float(m.group(1) or m.group(2))
        v2 = _to_float(m.group(3))
        b_min = int(v1 * 1_000_000 / rate)
        b_max = int(v2 * 1_000_000 / rate)
        if b_min > b_max:
            b_min, b_max = b_max, b_min
        return b_min, b_max, m.span()

    # 1б. Диапазон в тысячах/юанях/рублях: "от 200 до 300 тыс юаней", "250-350 тыс"
    m = re.search(
        r"(?:от\s+(\d[\d\s]{0,11}(?:[.,]\d+)?)\s*до|(\d[\d\s]{0,11}(?:[.,]\d+)?)\s*[-–—])\s*(\d[\d\s]{0,11}(?:[.,]\d+)?)\s*(тыс\.?|тысяч|т\.?\s*р\.?|¥|юан[а-я]*|cny|₽|руб[а-я.]*)(?:\s*(¥|юан[а-я]*|cny|₽|руб[а-я.]*))?",
        low_src,
    )
    if m:
        n1, n2 = _to_float(m.group(1) or m.group(2)), _to_float(m.group(3))
        u1 = (m.group(4) or "").strip()
        u2 = (m.group(5) or "").strip()
        units = f"{u1} {u2}".strip()
        if u1.startswith("тыс") and n2 < 10_000:
            n1 *= 1000
            n2 *= 1000
        elif u1.startswith("т"):
            n1 *= 1000
            n2 *= 1000
        is_cny = any(k in units for k in ("¥", "юан", "cny"))
        is_rub = any(k in units for k in ("₽", "руб", "т.р", "тр")) or (not is_cny and n2 > 750_000)
        b_min = int(n1 / rate) if is_rub else int(n1)
        b_max = int(n2 / rate) if is_rub else int(n2)
        if b_min > b_max:
            b_min, b_max = b_max, b_min
        if 30_000 <= b_max <= 5_000_000:
            return b_min, b_max, m.span()

    # 2. Одно значение в миллионах рублей: "до 3 млн", "бюджет 3.5 млн руб"
    m = re.search(
        r"(?:(от|до)\s+)?(\d+(?:[.,]\d+)?)\s*(?:млн|миллион[а-я]*)(?:\s*(?:₽|руб[а-я.]*|р\.?))?",
        low_src,
    )
    if m:
        cny = int(_to_float(m.group(2)) * 1_000_000 / rate)
        if 30_000 <= cny <= 5_000_000:
            if m.group(1) == "от":
                return cny, None, m.span()
            return None, cny, m.span()

    # 3. Явные юани или тысячи: "до 250 тыс юаней", "300000 ¥", "2500 тыс руб"
    m = re.search(
        r"(?:(от|до)\s+)?(\d[\d\s]{0,11}(?:[.,]\d+)?)\s*(тыс\.?|тысяч|т\.?\s*р\.?|¥|юан[а-я]*|cny|₽|руб[а-я.]*)(?:\s*(¥|юан[а-я]*|cny|₽|руб[а-я.]*))?",
        low_src,
    )
    if m:
        num = _to_float(m.group(2))
        u1 = (m.group(3) or "").strip()
        u2 = (m.group(4) or "").strip()
        units = f"{u1} {u2}".strip()
        if u1.startswith("тыс") and num < 10_000:
            num *= 1000
        elif u1.startswith("т"):
            num *= 1000
        is_cny = any(k in units for k in ("¥", "юан", "cny"))
        is_rub = any(k in units for k in ("₽", "руб", "т.р", "тр")) or (not is_cny and num > 750_000)
        cny = int(num / rate) if is_rub else int(num)
        if 30_000 <= cny <= 5_000_000:
            if m.group(1) == "от":
                return cny, None, m.span()
            return None, cny, m.span()

    # 4. Голое число: 50 000..750 000 считаем юанями, >750 000..50 000 000 — рублями
    m = re.search(r"(?:(от|до)\s+)?(\d[\d\s]{4,10})\b", low_src)
    if m:
        num = _to_float(m.group(2))
        if 50_000 <= num <= 750_000:
            cny = int(num)
            return (cny, None, m.span()) if m.group(1) == "от" else (None, cny, m.span())
        if 750_000 < num <= 50_000_000:
            cny = int(num / rate)
            return (cny, None, m.span()) if m.group(1) == "от" else (None, cny, m.span())

    return None, None, None


def _extract_budget_cny(text):
    b_min, b_max, _ = _extract_budget_range_cny(text)
    return b_max or b_min


def _parse_wishes(brand_q, comment):
    raw = f"{brand_q} {comment}".strip()
    low = raw.lower()
    b_min, b_max, budget_span = _extract_budget_range_cny(low)

    # Вырезаем распознанные числовые ограничения, чтобы они не мешали поиску моделей
    spans = []
    if budget_span:
        spans.append(budget_span)

    min_power = max_power = None
    for m in re.finditer(r"(?:(от|до)\s+)?(\d{2,4})\s*(?:\+?\s*)?(?:л\.?\s*с\.?|сил[а-я]*|hp)\b", low):
        val = int(m.group(2))
        spans.append(m.span())
        if m.group(1) == "до":
            max_power = val
        else:
            min_power = val

    min_range = None
    for m in re.finditer(r"(?:запас[а-я]*\s+хода\s+)?(?:от\s+)?(\d{3,4})\s*км\b", low):
        min_range = int(m.group(1))
        spans.append(m.span())

    min_year = max_year = exact_year = None
    for m in re.finditer(r"(?:(от|до|не\s+старше)\s+)?(20[12]\d)(?:\s*г(?:од[а-я]*)?)?\b", low):
        y = int(m.group(2))
        prefix = (m.group(1) or "").strip()
        if prefix in ("от", "не старше"):
            min_year = y
            spans.append(m.span())
        elif prefix == "до":
            max_year = y
            spans.append(m.span())
        elif "год" in m.group(0):
            exact_year = y
            spans.append(m.span())

    want_engine = None
    avoid_engines = set()
    engine_patterns = [
        ("electric", r"электр[а-я]*|\bev\b"),
        ("hybrid", r"гибрид[а-я]*|\bphev\b|\berev\b|последовател[а-я]*"),
        ("petrol", r"бензин[а-я]*|двс"),
    ]
    for code, pat in engine_patterns:
        for m in re.finditer(rf"(?:(не|без|кроме)\s+)?(?:{pat})", low):
            if m.group(1):
                avoid_engines.add(code)
            elif want_engine is None:
                want_engine = code

    prefer_new = bool(re.search(r"\bнов[а-я]*|свеж[а-я]*|до\s*3\s*лет", low))

    # Удаляем распознанные числовые блоки (бюджет, мощность, пробег, год с приставкой) для чистого поиска модели
    chars = list(low)
    for start, end in spans:
        for idx in range(start, end):
            chars[idx] = " "
    model_source = "".join(chars)
    expanded = _expand_aliases(model_source)
    tokens = set(re.findall(r"[a-zа-яё0-9+]+", expanded))
    compact = re.sub(r"\s+", "", expanded)

    return {
        "brand_q_norm": _expand_aliases(brand_q),
        "text_norm": expanded,
        "tokens": tokens,
        "compact": compact,
        "budget_min": b_min,
        "budget_max": b_max,
        "want_engine": want_engine,
        "avoid_engines": avoid_engines,
        "min_power": min_power,
        "max_power": max_power,
        "min_range": min_range,
        "min_year": min_year,
        "max_year": max_year,
        "exact_year": exact_year,
        "prefer_new": prefer_new,
    }


def _strip_brand_prefix(model_norm, brand_norm):
    if brand_norm and model_norm.startswith(brand_norm + " "):
        return model_norm[len(brand_norm) + 1:].strip()
    first_word = brand_norm.split()[0] if brand_norm else ""
    if first_word and model_norm.startswith(first_word + " "):
        return model_norm[len(first_word) + 1:].strip()
    return model_norm


def _pick_car(brand_q, comment):
    w = _parse_wishes(brand_q, comment)
    if not w["text_norm"] and w["budget_min"] is None and w["budget_max"] is None and not w["want_engine"]:
        return None

    cars = list(Car.objects.select_related("brand").all())
    if not cars:
        return None

    brand_q_tokens = set(re.findall(r"[a-zа-яё0-9+]+", w["brand_q_norm"]))
    budget_target = None
    if w["budget_min"] is not None and w["budget_max"] is not None:
        budget_target = (w["budget_min"] + w["budget_max"]) / 2
    elif w["budget_max"] is not None:
        budget_target = w["budget_max"]
    elif w["budget_min"] is not None:
        budget_target = w["budget_min"]

    best_car, best_score = None, 0
    for c in cars:
        score = 0.0
        b_norm = _norm_text(c.brand.name)
        b_tokens = set(re.findall(r"[a-zа-яё0-9+]+", b_norm))
        m_norm = _norm_text(c.name)
        m_pure = _strip_brand_prefix(m_norm, b_norm)
        m_tokens = re.findall(r"[a-zа-яё0-9+]+", m_pure)
        m_compact = re.sub(r"\s+", "", m_pure)

        brand_matched = bool(b_tokens) and (
            b_norm in w["text_norm"] or b_tokens.issubset(w["tokens"])
        )
        if brand_matched:
            score += 60
            if brand_q_tokens and b_tokens.intersection(brand_q_tokens):
                score += 40

        # Совпадение по чистой модели (без дублирующего слова бренда)
        if m_pure and (
            re.search(rf"(?<![a-zа-яё0-9]){re.escape(m_pure)}(?![a-zа-яё0-9])", w["text_norm"])
            or (len(m_compact) >= 2 and m_compact in w["compact"])
        ):
            score += 180
        elif m_tokens:
            matched_tokens = [
                t for t in m_tokens
                if t in w["tokens"] and (len(t) >= 2 or brand_matched)
            ]
            if matched_tokens:
                score += 140 * (len(matched_tokens) / len(m_tokens))

        # Двигатель
        if c.engine in w["avoid_engines"]:
            score -= 60
        elif w["want_engine"]:
            score += 45 if c.engine == w["want_engine"] else -35

        # Бюджет
        price = float(c.price_cny)
        if w["budget_min"] is not None and w["budget_max"] is not None:
            if w["budget_min"] <= price <= w["budget_max"]:
                score += 50
            else:
                score -= 35
        elif w["budget_max"] is not None:
            if price <= w["budget_max"]:
                # Чем ближе к бюджету сверху вниз, тем релевантнее
                closeness = 1 - abs(w["budget_max"] - price) / max(w["budget_max"], 1)
                score += 40 + 15 * max(closeness, 0)
            elif price <= w["budget_max"] * 1.15:
                score -= 20
            else:
                score -= 60
        elif w["budget_min"] is not None:
            score += 35 if price >= w["budget_min"] else -40

        # Мощность
        if w["min_power"] is not None:
            score += 25 if c.power >= w["min_power"] else -25
        if w["max_power"] is not None:
            score += 25 if c.power <= w["max_power"] else -25

        # Запас хода
        if w["min_range"] is not None:
            score += 25 if c.range_km >= w["min_range"] else -25

        # Год
        if w["exact_year"] is not None:
            if c.year == w["exact_year"]:
                score += 35
            elif abs(c.year - w["exact_year"]) == 1:
                score += 10
            else:
                score -= 20
        if w["min_year"] is not None:
            score += 25 if c.year >= w["min_year"] else -25
        if w["max_year"] is not None:
            score += 25 if c.year <= w["max_year"] else -25
        if w["prefer_new"]:
            if c.year >= 2024:
                score += 15
            elif c.year == 2023:
                score += 8

        if score > best_score:
            best_score, best_car = score, c
        elif score == best_score and score > 0 and best_car:
            if w["prefer_new"] and c.year != best_car.year:
                if c.year > best_car.year:
                    best_car = c
            elif budget_target is not None:
                if abs(price - budget_target) < abs(float(best_car.price_cny) - budget_target):
                    best_car = c
    return best_car


def _pick_trim(car, comment):
    if not car or not comment:
        return None
    low = comment.lower()
    trims = list(car.trims.all())
    if not trims:
        return None
    if re.search(r"\bбазов[а-я]*|\bстандарт[а-я]*", low):
        return None
    trim_aliases = {
        "comfort": ("comfort", "комфорт"),
        "prestige": ("prestige", "престиж"),
    }
    for t in trims:
        t_low = t.name.lower()
        keys = trim_aliases.get(t_low, (t_low,))
        for k in keys:
            if re.search(rf"(?:без|не\s+нуж[а-я]*)\s+{re.escape(k)}", low):
                break
            if k in low:
                return t
    if re.search(r"\bмаксимальн[а-я]*|\bтоп[а-я]*|\bполн[а-я]*\s+комплект", low):
        return max(trims, key=lambda t: t.extra_cny)
    return None


def _pick_options(comment):
    if not comment:
        return []
    low = comment.lower()
    option_stems = {
        "зимний пакет": ("зимн", "подогрев", "обогрев"),
        "ковры премиум": ("ковр", "коврик"),
        "тонировка": ("тонир",),
        "сигнализация": ("сигнал", "автозапуск", "охран"),
    }
    chosen = []
    for opt in Option.objects.all():
        stems = option_stems.get(opt.name.lower())
        if not stems:
            stems = tuple(w[:5] for w in _norm_text(opt.name).split() if len(w) >= 4)
        negated = any(re.search(rf"(?:без|не\s+нуж[а-я]*|не\s+надо)\s+[a-zа-яё]*{re.escape(s)}", low) for s in stems)
        if not negated and any(s in low for s in stems):
            chosen.append(opt)
    return chosen


@require_POST
def quick(request):
    name = request.POST.get("name", "").strip()
    phone = request.POST.get("phone", "").strip()
    if not name or not digits_ok(phone) or not request.POST.get("consent"):
        return JsonResponse({"ok": False, "error": "Проверьте имя, телефон и согласие"}, status=400)
    brand_q = request.POST.get("brand", "").strip()
    comment = request.POST.get("comment", "").strip()
    car = _pick_car(brand_q, comment)
    trim = _pick_trim(car, comment)
    chosen_options = _pick_options(comment)
    total = (car.price_cny if car else Decimal("0")) + (trim.extra_cny if trim else Decimal("0"))
    for opt in chosen_options:
        total += opt.price_cny

    full_comment = f"Марка: {brand_q}. {comment}".strip() if brand_q else comment
    order = Order.objects.create(
        car=car,
        trim=trim,
        user=request.user if request.user.is_authenticated else None,
        name=name,
        phone=phone,
        comment=full_comment,
        total_cny=total,
    )
    if chosen_options:
        order.options.set(chosen_options)
    Message.objects.create(kind="request", name=name, phone=phone, text=full_comment)
    return JsonResponse({"ok": True, "car": car.full_name if car else None})
