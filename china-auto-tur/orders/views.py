from django.http import JsonResponse
from django.shortcuts import render, redirect, get_object_or_404
from django.views.decorators.http import require_POST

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
    "бид": "byd",
    "лисян": "li",
    "ли авто": "li",
    "лиавто": "li",
    "джили": "geely",
    "чери": "chery",
    "танк": "tank",
    "чанган": "changan",
    "войя": "voyah",
    "аватр": "avatr",
    "эксид": "exeed",
    "омода": "omoda",
    "джетур": "jetour",
    "сяоми": "xiaomi",
    "монжаро": "monjaro",
}


def _extract_budget_cny(text):
    import re
    m = re.search(r"(\d[\d\s]{1,8})\s*(тыс|тысяч|¥|юан)", text)
    if m:
        num = int(re.sub(r"\s+", "", m.group(1)))
        if m.group(2).startswith("тыс") and num < 10000:
            num *= 1000
        if 50000 <= num <= 2000000:
            return num
    for m in re.finditer(r"\b(\d{5,7})\b", text):
        num = int(m.group(1))
        if 50000 <= num <= 2000000:
            return num
    return None


def _pick_car(brand_q, comment):
    text = f"{brand_q} {comment}".lower()
    for ru, en in _BRAND_ALIASES.items():
        if ru in text:
            text += f" {en}"

    budget = _extract_budget_cny(text)
    want_engine = None
    if "электр" in text:
        want_engine = "electric"
    elif "гибрид" in text:
        want_engine = "hybrid"
    elif "бензин" in text:
        want_engine = "petrol"
    prefer_new = "нов" in text or "до 3" in text

    best_car, best_score = None, 0
    for c in Car.objects.select_related("brand").all():
        score = 0
        b_name = c.brand.name.lower()
        m_name = c.name.lower()
        if m_name in text:
            score += 100
        elif any(w in text for w in m_name.split() if len(w) > 1):
            score += 60
        if b_name in text:
            score += 50
        if want_engine and c.engine == want_engine:
            score += 20
        if budget is not None:
            if c.price_cny <= budget:
                score += 30
            else:
                score -= 20
        if prefer_new and c.year >= 2023:
            score += 10
        if score > best_score:
            best_score, best_car = score, c
        elif score == best_score and score > 0 and best_car:
            if prefer_new and c.year > best_car.year:
                best_car = c
            elif budget is not None and abs(c.price_cny - budget) < abs(best_car.price_cny - budget):
                best_car = c
    return best_car


@require_POST
def quick(request):
    name = request.POST.get("name", "").strip()
    phone = request.POST.get("phone", "").strip()
    if not name or not digits_ok(phone) or not request.POST.get("consent"):
        return JsonResponse({"ok": False, "error": "Проверьте имя, телефон и согласие"}, status=400)
    brand_q = request.POST.get("brand", "").strip()
    comment = request.POST.get("comment", "").strip()
    car = _pick_car(brand_q, comment)
    full_comment = f"Марка: {brand_q}. {comment}".strip() if brand_q else comment
    Order.objects.create(
        car=car,
        user=request.user if request.user.is_authenticated else None,
        name=name,
        phone=phone,
        comment=full_comment,
        total_cny=car.price_cny if car else 0,
    )
    Message.objects.create(kind="request", name=name, phone=phone, text=full_comment)
    return JsonResponse({"ok": True})
