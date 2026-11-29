from django.contrib import admin
from .models import HeroSlide, Poll, PollOption


@admin.register(HeroSlide)
class HeroSlideAdmin(admin.ModelAdmin):
    list_display = ("title", "order", "active")
    list_editable = ("order", "active")
    ordering = ("order",)


class PollOptionInline(admin.TabularInline):
    model = PollOption
    extra = 3


@admin.register(Poll)
class PollAdmin(admin.ModelAdmin):
    list_display = ("question", "active", "created")
    list_editable = ("active",)
    inlines = [PollOptionInline]
