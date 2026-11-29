from django import forms
from .models import Article


class ArticleForm(forms.ModelForm):
    class Meta:
        model = Article
        fields = ("title", "lead", "body")
        widgets = {
            "title": forms.TextInput(attrs={"placeholder": "Например: Обзор нового Zeekr 001"}),
            "lead": forms.Textarea(attrs={"rows": 2, "placeholder": "Короткое описание в 1–2 предложения..."}),
            "body": forms.Textarea(attrs={"rows": 8, "placeholder": "Полный текст новости или обзора..."}),
        }