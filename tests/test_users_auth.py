import re
from datetime import timedelta

import pytest
from django.conf import settings
from django.contrib.auth import get_user_model
from django.contrib.auth.models import Group, Permission
from django.core import mail
from django.urls import reverse
from django.utils import timezone

from bookings.models import Booking
from pets.models import Pet
from rooms.models import Room

pytestmark = pytest.mark.django_db
User = get_user_model()


@pytest.fixture
def two_users():
    """Два пользователя с питомцами, местами и собственными бронированиями"""
    user_a = User.objects.create_user(
        username="user_a",
        email="a@example.com",
        name="Анна Иванова",
        password="StrongPassword123!",
    )
    user_b = User.objects.create_user(
        username="user_b",
        email="b@example.com",
        name="Сергей Петров",
        password="StrongPassword456!",
    )
    pet_a = Pet.objects.create(
        name="Барсик",
        species="кошка",
        age_months=18,
        weight_kg=4.5,
        is_vaccinated=True,
        owner=user_a,
    )
    pet_b = Pet.objects.create(
        name="Рекс",
        species="собака",
        age_months=36,
        weight_kg=24.0,
        is_vaccinated=True,
        owner=user_b,
    )
    room_s = Room.objects.create(
        name="Вольер 1", size="малое", price_per_night=800
    )
    room_l = Room.objects.create(
        name="Апартаменты 1", size="большое", price_per_night=1800
    )
    start = timezone.localdate() + timedelta(days=10)
    booking_a = Booking.objects.create(
        pet=pet_a,
        room=room_s,
        user=user_a,
        check_in=start,
        check_out=start + timedelta(days=3),
    )
    booking_b = Booking.objects.create(
        pet=pet_b,
        room=room_l,
        user=user_b,
        check_in=start,
        check_out=start + timedelta(days=4),
    )
    return {
        "user_a": user_a,
        "user_b": user_b,
        "pet_a": pet_a,
        "room_s": room_s,
        "booking_a": booking_a,
        "booking_b": booking_b,
        "start": start,
    }


def test_custom_user_model_configured():
    """Используется пользовательская модель users.User"""
    assert settings.AUTH_USER_MODEL == "users.User"
    assert User._meta.label == "users.User"


def test_register_creates_hashed_user_and_redirects_done(client):
    """Регистрация создаёт пользователя с хешем пароля и ведёт на done"""
    resp = client.post(
        reverse("users:register"),
        {
            "username": "newclient",
            "name": "Новый Клиент",
            "email": "new@example.com",
            "phone": "+7 900 123 45 67",
            "password1": "ComplexPass2026!",
            "password2": "ComplexPass2026!",
        },
    )
    assert resp.status_code == 302
    assert resp["Location"] == reverse("users:register_done")
    done = client.get(resp["Location"])
    assert done.status_code == 200
    assert "Регистрация завершена" in done.content.decode()
    user = User.objects.get(username="newclient")
    assert user.password != "ComplexPass2026!"
    assert user.check_password("ComplexPass2026!")


def test_register_custom_validators(client, two_users):
    """Проверка уникальности email и запрет пароля равного логину"""
    resp_email = client.post(
        reverse("users:register"),
        {
            "username": "unique_user",
            "name": "Тест",
            "email": "a@example.com",
            "password1": "ComplexPass2026!",
            "password2": "ComplexPass2026!",
        },
    )
    assert resp_email.status_code == 200
    assert "email" in resp_email.context["form"].errors

    resp_same = client.post(
        reverse("users:register"),
        {
            "username": "SamePass99!",
            "name": "Тест",
            "email": "unique@example.com",
            "password1": "SamePass99!",
            "password2": "SamePass99!",
        },
    )
    assert resp_same.status_code == 200
    assert "password2" in resp_same.context["form"].errors


def test_login_logout_and_navigation(client, two_users):
    """Вход по LoginForm, отображение имени и выход только через POST"""
    anon = client.get("/")
    assert "Войти" in anon.content.decode()

    bad = client.post(
        reverse("users:login"),
        {"username": "user_a", "password": "wrong"},
    )
    assert bad.status_code == 200
    assert bad.context["form"].errors

    ok = client.post(
        reverse("users:login"),
        {"username": "user_a", "password": "StrongPassword123!"},
    )
    assert ok.status_code == 302
    home = client.get("/")
    assert "Анна Иванова" in home.content.decode()
    assert "Мой профиль" in home.content.decode()

    assert client.get(reverse("users:logout")).status_code == 405
    out = client.post(reverse("users:logout"))
    assert out.status_code == 302
    assert "Войти" in client.get("/").content.decode()


def test_profile_requires_login_and_keeps_username(client, two_users):
    """Профиль требует вход, обновляет имя/email, не меняет username"""
    url = reverse("users:profile")
    assert client.get(url).status_code == 302

    client.force_login(two_users["user_a"])
    resp = client.post(
        url,
        {
            "username": "hacked_login",
            "name": "Анна Новая",
            "email": "anna.new@example.com",
            "phone": "+7 999 000 11 22",
        },
    )
    assert resp.status_code == 302
    user_a = two_users["user_a"]
    user_a.refresh_from_db()
    assert user_a.username == "user_a"
    assert user_a.name == "Анна Новая"
    assert user_a.email == "anna.new@example.com"


def test_password_change_and_reset_flow(client, two_users):
    """Смена пароля и полное восстановление по ссылке из письма"""
    client.force_login(two_users["user_a"])
    resp = client.post(
        reverse("users:password_change"),
        {
            "old_password": "StrongPassword123!",
            "new_password1": "NewStrongPass789!",
            "new_password2": "NewStrongPass789!",
        },
    )
    assert resp.status_code == 302
    assert resp["Location"] == reverse("users:password_change_done")
    client.post(reverse("users:logout"))

    reset = client.post(
        reverse("users:password_reset"),
        {"email": "a@example.com"},
    )
    assert reset.status_code == 302
    assert len(mail.outbox) == 1
    match = re.search(r"/users/password-reset/[^/\s]+/[^/\s]+/",
                      mail.outbox[0].body)
    assert match is not None
    confirm_url = match.group(0)
    confirm_get = client.get(confirm_url, follow=True)
    assert confirm_get.status_code == 200
    token_url = confirm_get.request["PATH_INFO"]
    confirm_post = client.post(
        token_url,
        {
            "new_password1": "ResetPass2026!",
            "new_password2": "ResetPass2026!",
        },
    )
    assert confirm_post.status_code == 302
    assert confirm_post["Location"] == reverse("users:password_reset_complete")
    two_users["user_a"].refresh_from_db()
    assert two_users["user_a"].check_password("ResetPass2026!")


def test_bookings_access_control_between_users(client, two_users):
    """Аноним идёт на вход; пользователь А не видит и не меняет бронь Б"""
    b_a = two_users["booking_a"]
    b_b = two_users["booking_b"]

    for url in [
        "/bookings/",
        f"/bookings/{b_a.pk}/",
        "/bookings/create/",
        f"/bookings/{b_a.pk}/edit/",
    ]:
        r = client.get(url)
        assert r.status_code == 302
        assert "/users/login/" in r["Location"]

    r_cancel = client.post(f"/bookings/{b_a.pk}/cancel/")
    assert r_cancel.status_code == 302
    assert "/users/login/" in r_cancel["Location"]

    # Публичные разделы остаются доступны анонимным пользователям
    for pub in ["/", "/rooms/", "/bookings/statistics/"]:
        assert client.get(pub).status_code == 200

    client.force_login(two_users["user_a"])
    list_resp = client.get("/bookings/")
    assert list(list_resp.context["bookings"]) == [b_a]
    assert client.get(f"/bookings/{b_a.pk}/").status_code == 200
    assert client.get(f"/bookings/{b_b.pk}/").status_code == 404
    assert client.get(f"/bookings/{b_b.pk}/edit/").status_code == 404
    assert client.post(f"/bookings/{b_b.pk}/cancel/").status_code == 404
    b_b.refresh_from_db()
    assert b_b.status == Booking.Status.ACTIVE


def test_groups_custom_permission_and_context_processor(client, two_users):
    """Группа, пользовательское разрешение и переменная is_manager"""
    user_a = two_users["user_a"]
    user_b = two_users["user_b"]
    group, _ = Group.objects.get_or_create(name="Менеджеры бронирований")
    perms = Permission.objects.filter(
        content_type__app_label="bookings",
        codename__in=["view_booking", "change_booking", "cancel_booking"],
    )
    assert perms.count() == 3
    group.permissions.set(perms)
    user_a.groups.add(group)

    client.force_login(user_a)
    resp_a = client.get("/")
    assert resp_a.context["is_manager"] is True
    assert "Менеджер" in resp_a.content.decode()
    assert user_a.has_perm("bookings.cancel_booking")

    client.force_login(user_b)
    resp_b = client.get("/")
    assert resp_b.context["is_manager"] is False
    assert "Менеджер" not in resp_b.content.decode()

    perm = Permission.objects.get(
        content_type__app_label="bookings",
        codename="cancel_booking",
    )
    user_b.user_permissions.add(perm)
    user_b = User.objects.get(pk=user_b.pk)
    assert user_b.has_perm("bookings.cancel_booking")
    user_b.user_permissions.remove(perm)
    user_b = User.objects.get(pk=user_b.pk)
    assert not user_b.has_perm("bookings.cancel_booking")
