from django.urls import path
from . import views

urlpatterns = [
    path("", views.news, name="news"),
    path("add/", views.news_add, name="news_add"),
    path("<slug:slug>/", views.article, name="article"),
]
