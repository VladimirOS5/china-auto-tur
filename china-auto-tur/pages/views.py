from django.db.models import F
from django.http import JsonResponse
from django.shortcuts import render, redirect
from django.urls import reverse
from django.views.decorators.http import require_POST
from .models import BannerSlide, Message, Poll, PollOption
from blog.models import Article
from catalog.models import Brand, Car
from config.utils import digits_ok
from orders.models import Order


def _get_active_poll():
    poll = Poll.objects.filter(active=True).prefetch_related("options").first()
    if not poll:
        poll = Poll.objects.create(question="Какой тип двигателя из Китая вы бы выбрали?")
        PollOption.objects.bulk_create([
            PollOption(poll=poll, text="Электромобиль (Zeekr, BYD, Avatr)"),
            PollOption(poll=poll, text="Гибрид (Li Auto, Voyah, Aito)"),
            PollOption(poll=poll, text="Бензин (Geely, Chery, Haval)"),
        ])
    return poll


def _poll_payload(poll):
    opts = list(poll.options.all())
    total = sum(o.votes for o in opts)
    return total, [
        {
            "id": o.pk,
            "text": o.text,
            "votes": o.votes,
            "pct": round(o.votes * 100 / total) if total else 0,
        }
        for o in opts
    ]


def home(request):
    slides = BannerSlide.objects.filter(active=True)[:3]
    all_cars = Car.objects.select_related("brand").all()
    poll = _get_active_poll()
    poll_total, poll_options = _poll_payload(poll)
    voted_polls = request.session.get("voted_polls", [])
    return render(
        request,
        "home.html",
        {
            "brands": Brand.objects.all(),
            "cars": all_cars[:3],
            "all_cars": all_cars,
            "articles": Article.objects.all()[:3],
            "slides": slides,
            "sent": request.GET.get("sent") == "1",
            "poll": poll,
            "poll_options": poll_options,
            "poll_total": poll_total,
            "poll_voted": poll.pk in voted_polls,
        },
    )


@require_POST
def poll_vote(request):
    option_id = request.POST.get("option_id", "")
    if not option_id.isdigit():
        return JsonResponse({"ok": False, "error": "Выберите вариант ответа"}, status=400)
    option = PollOption.objects.select_related("poll").filter(pk=int(option_id)).first()
    if not option or not option.poll.active:
        return JsonResponse({"ok": False, "error": "Вариант не найден"}, status=404)
    poll = option.poll
    voted_polls = list(request.session.get("voted_polls", []))
    if poll.pk in voted_polls:
        total, options = _poll_payload(poll)
        return JsonResponse(
            {"ok": False, "error": "Вы уже голосовали в этом опросе", "total": total, "options": options},
            status=400,
        )
    PollOption.objects.filter(pk=option.pk).update(votes=F("votes") + 1)
    voted_polls.append(poll.pk)
    request.session["voted_polls"] = voted_polls
    total, options = _poll_payload(poll)
    return JsonResponse({"ok": True, "total": total, "voted_option": option.pk, "options": options})


@require_POST
def callback(request):
    phone = request.POST.get("phone", "").strip()
    if digits_ok(phone):
        Message.objects.create(kind="callback", phone=phone)
        Order.objects.create(
            user=request.user if request.user.is_authenticated else None,
            name="Обратный звонок",
            phone=phone,
            comment="Запрос звонка с главной",
        )
        return redirect(reverse("home") + "?sent=1")
    return redirect("home")


def about(request):
    return render(request, "about.html")


def contacts(request):
    errors, form = {}, {}
    if request.method == "POST":
        form = request.POST
        if not form.get("name", "").strip():
            errors["name"] = "Напишите имя"
        if not digits_ok(form.get("phone", "")):
            errors["phone"] = "Телефон в формате +7 и 10 цифр"
        if not form.get("consent"):
            errors["consent"] = "Нужно согласие"
        if not errors:
            Message.objects.create(
                kind="feedback",
                name=form["name"],
                phone=form["phone"],
                text=form.get("text", ""),
            )
            Order.objects.create(
                user=request.user if request.user.is_authenticated else None,
                name=form["name"].strip(),
                phone=form["phone"].strip(),
                comment=form.get("text", ""),
            )
            return redirect(reverse("contacts") + "?sent=1")
    return render(
        request,
        "contacts.html",
        {"errors": errors, "form": form, "sent": request.GET.get("sent") == "1"},
    )


def policy(request):
    return render(request, "policy.html")


def not_found(request, exception=None):
    return render(request, "404.html", status=404)


def robots(request):
    base = f"{request.scheme}://{request.get_host()}"
    return render(request, "robots.txt", {"base": base}, content_type="text/plain")


def sitemap(request):
    base = f"{request.scheme}://{request.get_host()}"
    return render(
        request,
        "sitemap.xml",
        {"base": base, "cars": Car.objects.all(), "articles": Article.objects.all()},
        content_type="application/xml",
    )


def llms_txt(request):
    base = f"{request.scheme}://{request.get_host()}"
    return render(
        request,
        "llms.txt",
        {"base": base, "cars": Car.objects.select_related("brand").all()},
        content_type="text/plain; charset=utf-8",
    )


def handler404(request, exception=None):
    # своя страница 404 вместо стандартной заглушки Django
    return render(request, "404.html", status=404)
