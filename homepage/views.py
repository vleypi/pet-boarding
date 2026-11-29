from django.db.models import F
from django.utils import timezone
from django.views.generic import TemplateView

from bookings.models import Booking
from config.utils import DataMixin
from src.constants import (
    ALLOWED_SPECIES,
    MEDIUM_ROOM_MAX_WEIGHT,
    MIN_AGE_MONTHS,
    SIZE_LARGE,
    SIZE_MEDIUM,
    SIZE_SMALL,
    SMALL_ROOM_MAX_WEIGHT,
)

UPCOMING_LIMIT = 3


class HomePageView(DataMixin, TemplateView):
    """Главная страница: описание гостиницы, условия приёма и разделы"""

    template_name = "homepage/index.html"
    title_page = "Главная"
    extra_context = {
        "species": sorted(ALLOWED_SPECIES),
        "min_age_months": MIN_AGE_MONTHS,
        "size_small": SIZE_SMALL,
        "size_medium": SIZE_MEDIUM,
        "size_large": SIZE_LARGE,
        "small_max": SMALL_ROOM_MAX_WEIGHT,
        "medium_max": MEDIUM_ROOM_MAX_WEIGHT,
    }

    def get_context_data(self, **kwargs):
        """Добавить ближайшие активные заезды в контекст главной страницы"""
        context = super().get_context_data(**kwargs)
        context["upcoming"] = (
            Booking.objects.active()
            .filter(check_in__gte=timezone.localdate())
            .order_by("check_in")
            .values(
                "id",
                "check_in",
                pet_name=F("pet__name"),
                room_name=F("room__name"),
            )[:UPCOMING_LIMIT]
        )
        return context
