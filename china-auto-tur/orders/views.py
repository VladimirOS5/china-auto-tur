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


@require_POST
def quick(request):
    name = request.POST.get("name", "").strip()
    phone = request.POST.get("phone", "").strip()
    if not name or not digits_ok(phone) or not request.POST.get("consent"):
        return JsonResponse({"ok": False, "error": "Проверьте имя, телефон и согласие"}, status=400)
    brand_q = request.POST.get("brand", "").strip()
    comment = request.POST.get("comment", "").strip()
    car = None
    if brand_q:
        car = (
            Car.objects.filter(name__icontains=brand_q).first()
            or Car.objects.filter(brand__name__icontains=brand_q).first()
        )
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
