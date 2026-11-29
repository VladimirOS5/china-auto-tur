import re
import time

from django.http import HttpResponseForbidden
from django.shortcuts import render, get_object_or_404, redirect
from django.utils.text import slugify

from .models import Article

_CYR = {
    "а": "a", "б": "b", "в": "v", "г": "g", "д": "d", "е": "e", "ё": "yo",
    "ж": "zh", "з": "z", "и": "i", "й": "y", "к": "k", "л": "l", "м": "m",
    "н": "n", "о": "o", "п": "p", "р": "r", "с": "s", "т": "t", "у": "u",
    "ф": "f", "х": "kh", "ц": "ts", "ч": "ch", "ш": "sh", "щ": "shch",
    "ъ": "", "ы": "y", "ь": "", "э": "e", "ю": "yu", "я": "ya",
}


def _is_staff(user):
    return user.is_authenticated and (
        user.is_staff or user.groups.filter(name="managers").exists()
    )


def _make_slug(title):
    trans = "".join(str(_CYR.get(ch, ch)) for ch in title.lower())
    base = slugify(trans) or f"news-{int(time.time())}"
    slug = base
    n = 2
    while Article.objects.filter(slug=slug).exists():
        slug = f"{base}-{n}"
        n += 1
    return slug


def news(request):
    return render(
        request,
        "news.html",
        {"articles": Article.objects.all(), "can_post": _is_staff(request.user)},
    )


def news_add(request):
    if not request.user.is_authenticated:
        return redirect("/accounts/login/")
    if not _is_staff(request.user):
        return HttpResponseForbidden("Доступ только для сотрудников")

    error = ""
    form = {"title": "", "lead": "", "body": ""}
    if request.method == "POST":
        title = request.POST.get("title", "").strip()
        lead = request.POST.get("lead", "").strip()
        body = request.POST.get("body", "").strip()
        form = {"title": title, "lead": lead, "body": body}
        if not title or not body:
            error = "Заполните заголовок и текст новости"
        else:
            a = Article.objects.create(
                title=title,
                slug=_make_slug(title),
                lead=lead,
                body=body,
            )
            return redirect("article", slug=a.slug)
    return render(request, "news_add.html", {"form": form, "error": error})


def article(request, slug):
    a = get_object_or_404(Article, slug=slug)
    # оглавление из заголовков h2 с id: якоря в начале статьи
    anchors = re.findall(r"<h2 id=\"([^\"]+)\">([^<]+)</h2>", a.body)
    others = Article.objects.exclude(pk=a.pk)[:3]
    return render(request, "article.html", {"a": a, "anchors": anchors, "others": others})
