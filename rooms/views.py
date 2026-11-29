from datetime import date, timedelta

from django.contrib import messages
from django.http import HttpRequest, HttpResponse
from django.shortcuts import render
from django.utils import timezone
from django.views.generic import DetailView, ListView, UpdateView

from bookings.models import Booking
from config.utils import DataMixin
from rooms.forms import RoomPhotoForm
from rooms.models import Room
from src.constants import ROOM_SIZES
from src.exceptions import BookingError
from src.models.bookings import validate_period


class RoomListView(DataMixin, ListView):
    """Список мест по тарифу, при выборе размера только места этого размера"""

    model = Room
    template_name = "rooms/room_list.html"
    context_object_name = "rooms"
    paginate_by = None
    title_page = "Места"

    def get_queryset(self):
        """Отфильтровать места по размеру и отсортировать по тарифу"""
        size = self.request.GET.get("size", "")
        self.size = size if size in ROOM_SIZES else ""
        rooms = Room.objects.order_by("price_per_night", "name")
        if self.size:
            rooms = rooms.filter(size=self.size)
        return rooms

    def get_context_data(self, **kwargs):
        """Добавить список размеров и выбранный фильтр в контекст"""
        context = super().get_context_data(**kwargs)
        return self.get_mixin_context(
            context,
            sizes=ROOM_SIZES,
            size=self.size,
        )


def available_rooms(request: HttpRequest) -> HttpResponse:
    """Поиск мест, свободных на выбранный период"""
    check_in_text = request.GET.get("check_in", "")
    check_out_text = request.GET.get("check_out", "")
    size = request.GET.get("size", "")
    if size not in ROOM_SIZES:
        size = ""
    context = {
        "check_in": check_in_text,
        "check_out": check_out_text,
        "size": size,
        "sizes": ROOM_SIZES,
        "rooms": None,
        "error": "",
    }
    if check_in_text and check_out_text:
        try:
            check_in = date.fromisoformat(check_in_text)
            check_out = date.fromisoformat(check_out_text)
            validate_period(check_in, check_out)
        except ValueError:
            context["error"] = "даты нужно указать в формате ГГГГ-ММ-ДД"
        except BookingError as error:
            context["error"] = str(error)
        else:
            busy = Booking.objects.overlapping(check_in, check_out)
            rooms = Room.objects.exclude(
                id__in=busy.values("room_id")
            ).order_by("price_per_night", "name")
            if size:
                rooms = rooms.filter(size=size)
            context["rooms"] = rooms
    return render(request, "rooms/available.html", context)


class RoomDetailView(DataMixin, DetailView):
    """Карточка места по slug: тариф, занятость сегодня и активные брони"""

    model = Room
    template_name = "rooms/room_detail.html"
    context_object_name = "room"
    slug_field = "slug"
    slug_url_kwarg = "slug"

    def get_context_data(self, **kwargs):
        """Добавить статус занятости на сегодня и список активных броней"""
        context = super().get_context_data(**kwargs)
        today = timezone.localdate()
        tomorrow = today + timedelta(days=1)
        busy_today = Booking.objects.overlapping(today, tomorrow).filter(
            room=self.object
        )
        bookings = (
            self.object.bookings.active()
            .select_related("pet")
            .order_by("check_in")
        )
        return self.get_mixin_context(
            context,
            title=f"Место: {self.object.name}",
            is_free=not busy_today.exists(),
            bookings=bookings,
        )


class RoomPhotoUpdateView(DataMixin, UpdateView):
    """Загрузка фото места через форму RoomPhotoForm"""

    model = Room
    form_class = RoomPhotoForm
    template_name = "rooms/room_photo.html"
    context_object_name = "room"
    slug_field = "slug"
    slug_url_kwarg = "slug"

    def get_context_data(self, **kwargs):
        """Добавить заголовок страницы загрузки фото места"""
        context = super().get_context_data(**kwargs)
        return self.get_mixin_context(
            context,
            title=f"Фото: {self.object.name}",
        )

    def form_valid(self, form):
        """Сохранить фото места и показать сообщение об успехе"""
        response = super().form_valid(form)
        messages.success(
            self.request, f"Фото места «{self.object.name}» загружено"
        )
        return response
