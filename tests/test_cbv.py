from datetime import timedelta

import pytest
from django.utils import timezone

from bookings.models import Booking
from bookings.views import (
    BookingCreateView,
    BookingDetailView,
    BookingListView,
    BookingUpdateView,
)
from config.utils import DataMixin
from homepage.views import HomePageView
from pets.models import Pet
from rooms.models import Room
from users.models import User

pytestmark = pytest.mark.django_db


@pytest.fixture
def sample():
    """Владелец, питомец, место и активное бронирование"""
    owner = User.objects.create(username="anna", name="Иванова Анна",
                                phone="+7 1")
    pet = Pet.objects.create(
        name="Барсик",
        species="кошка",
        age_months=18,
        weight_kg=4.5,
        is_vaccinated=True,
        owner=owner,
    )
    room = Room.objects.create(
        name="Вольер 1",
        size="малое",
        price_per_night=800,
    )
    start = timezone.localdate() + timedelta(days=10)
    booking = Booking.objects.create(
        pet=pet,
        room=room,
        check_in=start,
        check_out=start + timedelta(days=3),
    )
    return {"owner": owner, "pet": pet, "room": room, "booking": booking}


def test_homepage_cbv_and_title(client, sample):
    """Главная страница работает на TemplateView с заголовком из DataMixin"""
    response = client.get("/")
    assert response.status_code == 200
    assert response.context["view"].__class__ is HomePageView
    assert "<title>Главная | Передержка</title>" in response.content.decode()


def test_booking_list_cbv_pagination_and_context(client, sample):
    """Список бронирований на ListView использует DataMixin и пагинацию"""
    client.force_login(sample["owner"])
    assert BookingListView.paginate_by == 5
    assert BookingListView.allow_empty is True
    response = client.get("/bookings/")
    assert response.status_code == 200
    body = response.content.decode()
    assert "<title>Бронирования | Передержка</title>" in body
    assert response.context["total_bookings"] == 1
    assert response.context["page_description"]


def test_booking_list_empty_and_bad_page(client, sample):
    """Пустая выборка даёт 200 (allow_empty), неверная страница даёт 404"""
    client.force_login(sample["owner"])
    empty_resp = client.get("/bookings/", {"q": "Несуществующий"})
    assert empty_resp.status_code == 200
    assert (
        "По выбранным условиям бронирований нет" in empty_resp.content.decode()
    )
    assert client.get("/bookings/", {"page": "abc"}).status_code == 404
    assert client.get("/bookings/", {"page": "999"}).status_code == 404


def test_booking_detail_cbv_and_title(client, sample):
    """Карточка бронирования на DetailView формирует заголовок с номером"""
    client.force_login(sample["owner"])
    booking = sample["booking"]
    response = client.get(booking.get_absolute_url())
    assert response.status_code == 200
    assert response.context["view"].__class__ is BookingDetailView
    expected = f"<title>Бронирование № {booking.pk} | Передержка</title>"
    assert expected in response.content.decode()


def test_booking_create_and_update_cbv_titles(client, sample):
    """CreateView и UpdateView передают заголовки через DataMixin"""
    client.force_login(sample["owner"])
    create_resp = client.get("/bookings/create/")
    assert create_resp.status_code == 200
    assert create_resp.context["view"].__class__ is BookingCreateView
    assert "<title>Новое бронирование | Передержка</title>" in (
        create_resp.content.decode()
    )

    booking = sample["booking"]
    update_resp = client.get(f"/bookings/{booking.pk}/edit/")
    assert update_resp.status_code == 200
    assert update_resp.context["view"].__class__ is BookingUpdateView
    expected = (
        f"<title>Изменение бронирования № {booking.pk} | Передержка</title>"
    )
    assert expected in update_resp.content.decode()


def test_rooms_and_pets_cbv_titles(client, sample):
    """Страницы мест и питомцев на CBV формируют заголовки через DataMixin"""
    room = sample["room"]
    pet = sample["pet"]

    rooms_resp = client.get("/rooms/")
    assert "<title>Места | Передержка</title>" in rooms_resp.content.decode()

    room_resp = client.get(room.get_absolute_url())
    assert f"<title>Место: {room.name} | Передержка</title>" in (
        room_resp.content.decode()
    )

    photo_resp = client.get(f"/rooms/{room.slug}/photo/")
    assert f"<title>Фото: {room.name} | Передержка</title>" in (
        photo_resp.content.decode()
    )

    pets_resp = client.get("/pets/")
    assert "<title>Питомцы | Передержка</title>" in pets_resp.content.decode()

    pet_resp = client.get(pet.get_absolute_url())
    assert f"<title>{pet.name} | Передержка</title>" in (
        pet_resp.content.decode()
    )


def test_datamixin_does_not_mutate_shared_extra_context():
    """Инициализация представления не изменяет общий словарь DataMixin"""
    class FirstView(DataMixin):
        title_page = "Первая"

    class SecondView(DataMixin):
        pass

    first = FirstView()
    second = SecondView()
    assert first.extra_context["title"] == "Первая"
    assert "title" not in second.extra_context
    assert DataMixin.extra_context == {}
