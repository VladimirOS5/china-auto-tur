from django.db import models


class Message(models.Model):
    KIND = [
        ("feedback", "Обратная связь"),
        ("callback", "Обратный звонок"),
        ("request", "Заявка на подбор"),
    ]
    kind = models.CharField(max_length=20, choices=KIND, default="feedback")
    name = models.CharField(max_length=100, blank=True)
    phone = models.CharField(max_length=30)
    text = models.TextField(blank=True)
    created = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created"]
        verbose_name = "Сообщение"
        verbose_name_plural = "Сообщения"

    def __str__(self):
        return f"{self.get_kind_display()} {self.phone}"


class BannerSlide(models.Model):
    title = models.CharField("Название", max_length=100, blank=True)
    photo = models.ImageField("Фото авто", upload_to="slides/")
    order = models.PositiveIntegerField("Порядок", default=1)
    active = models.BooleanField("Показывать на сайте", default=True)

    class Meta:
        verbose_name = "Слайд"
        verbose_name_plural = "Слайды"
        ordering = ["order"]

    def __str__(self):
        return self.title or f"Слайд {self.pk}"


class Poll(models.Model):
    question = models.CharField("Вопрос", max_length=200)
    active = models.BooleanField("Показывать на сайте", default=True)
    created = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created"]
        verbose_name = "Опрос"
        verbose_name_plural = "Опросы"

    def __str__(self):
        return self.question


class PollOption(models.Model):
    poll = models.ForeignKey(Poll, related_name="options", on_delete=models.CASCADE)
    text = models.CharField("Вариант ответа", max_length=120)
    votes = models.PositiveIntegerField("Голосов", default=0)

    class Meta:
        ordering = ["id"]
        verbose_name = "Вариант ответа"
        verbose_name_plural = "Варианты ответа"

    def __str__(self):
        return f"{self.text} ({self.votes})"
