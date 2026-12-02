from django.db import connection
from django.http import HttpResponseForbidden
from django.shortcuts import render, get_object_or_404, redirect
from django.contrib.auth.decorators import login_required
from .models import Brand, Car, Purchase


def catalog(request):
    # динамический SQL: условия доклеиваем по выбранным фильтрам
    sql = """SELECT c.id, c.name, c.year, c.price_cny, c.photo, c.slug, c.power,
                    c.range_km, c.accel, b.name AS brand
             FROM catalog_car c JOIN catalog_brand b ON b.id = c.brand_id WHERE 1=1"""
    params = []
    brand = request.GET.get("brand", "")
    if brand.isdigit():
        sql += " AND b.id = %s"
        params.append(int(brand))
    low = request.GET.get("low", "")
    if low.isdigit():
        sql += " AND c.price_cny >= %s"
        params.append(int(low))
    high = request.GET.get("high", "")
    if high.isdigit():
        sql += " AND c.price_cny <= %s"
        params.append(int(high))
    sort = request.GET.get("sort", "year")
    sql += " ORDER BY " + {
        "price_up": "c.price_cny ASC",
        "price_down": "c.price_cny DESC",
        "year": "c.year DESC",
        "year_old": "c.year ASC",
    }.get(sort, "c.year DESC")
    with connection.cursor() as cur:
        cur.execute(sql, params)
        cols = [c[0] for c in cur.description]
        cars = [dict(zip(cols, row)) for row in cur.fetchall()]
    active_brand = Brand.objects.filter(id=int(brand)).first() if brand.isdigit() else None
    return render(
        request,
        "catalog.html",
        {
            "cars": cars,
            "brands": Brand.objects.all(),
            "brand": brand,
            "active_brand": active_brand,
            "low": low,
            "high": high,
            "sort": sort,
        },
    )


def car_page(request, slug):
    car = get_object_or_404(Car, slug=slug)
    similar = Car.objects.filter(brand=car.brand).exclude(pk=car.pk)[:3]
    viewed = request.session.get("viewed_cars", [])
    recent_ids = [cid for cid in viewed if cid != car.pk][:3]
    recent_cars = list(Car.objects.filter(pk__in=recent_ids).select_related("brand"))
    recent_cars.sort(key=lambda c: recent_ids.index(c.pk))
    request.session["viewed_cars"] = [car.pk] + [cid for cid in viewed if cid != car.pk][:5]
    return render(
        request,
        "car.html",
        {"car": car, "similar": similar, "recent_cars": recent_cars},
    )


def _is_manager(user):
    return user.is_staff or user.groups.filter(name="managers").exists()


def _is_buyer_or_manager(user):
    return _is_manager(user) or user.groups.filter(name="buyers").exists()


@login_required
def purchase_list(request):
    # байер видит свои закупки, менеджер и админ видят все
    if not _is_buyer_or_manager(request.user):
        return HttpResponseForbidden("Доступ только для байеров и менеджеров")
    is_manager = _is_manager(request.user)
    if is_manager:
        purchases = Purchase.objects.all()
    else:
        purchases = Purchase.objects.filter(buyer=request.user)
    return render(
        request,
        "purchases.html",
        {
            "purchases": purchases.select_related("car", "buyer"),
            "statuses": Purchase.STATUS,
        },
    )


@login_required
def purchase_add(request):
    # новая закупка: машина из каталога и заметка байера
    if not _is_buyer_or_manager(request.user):
        return HttpResponseForbidden("Доступ только для байеров и менеджеров")
    if request.method == "POST":
        car = Car.objects.filter(id=request.POST.get("car", "")).first()
        if car:
            Purchase.objects.create(
                car=car, buyer=request.user, note=request.POST.get("note", "")
            )
        return redirect("purchases")
    return render(request, "purchase_add.html", {"cars": Car.objects.all()})


@login_required
def purchase_status(request, pk):
    # байер двигает свою закупку по статусам, менеджер — любую
    if not _is_buyer_or_manager(request.user):
        return HttpResponseForbidden("Доступ только для байеров и менеджеров")
    if _is_manager(request.user):
        purchase = Purchase.objects.filter(pk=pk).first()
    else:
        purchase = Purchase.objects.filter(pk=pk, buyer=request.user).first()
    if purchase and request.POST.get("status") in dict(Purchase.STATUS):
        purchase.status = request.POST["status"]
        purchase.save()
    return redirect("purchases")
