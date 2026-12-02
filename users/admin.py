from django.contrib import admin
from django.contrib.auth.admin import UserAdmin
from django.db.models import Count

from bookings.models import Booking
from db.search import CyrillicSearchMixin
from pets.models import Pet
from users.models import User


class PetInline(admin.TabularInline):
    """Питомцы владельца внутри его карточки"""

    model = Pet
    fields = ("name", "species", "age_months", "weight_kg", "is_vaccinated")
    extra = 0
    show_change_link = True


class BookingInline(admin.TabularInline):
    """Бронирования пользователя внутри его карточки"""

    model = Booking
    fields = ("pet", "room", "check_in", "check_out", "status")
    extra = 0
    show_change_link = True


@admin.register(User)
class CustomUserAdmin(CyrillicSearchMixin, UserAdmin):
    """Список и карточка пользователей с полями предметной области"""

    list_display = (
        "id",
        "username",
        "name",
        "email",
        "phone",
        "role",
        "is_staff",
        "is_active",
        "pets_count",
    )
    list_display_links = ("id", "username", "name")
    list_filter = ("role", "is_staff", "is_active")
    search_fields = ("username", "name", "email", "phone")
    ordering = ("name", "username")
    list_per_page = 20
    inlines = (PetInline, BookingInline)

    fieldsets = UserAdmin.fieldsets + (
        ("Дополнительная информация", {"fields": ("name", "phone", "role")}),
    )
    add_fieldsets = UserAdmin.add_fieldsets + (
        (
            "Дополнительная информация",
            {"fields": ("name", "email", "phone", "role")},
        ),
    )

    def get_queryset(self, request):
        """Добавить к пользователям число питомцев"""
        return super().get_queryset(request).annotate(
            pets_total=Count("pets")
        )

    @admin.display(description="Питомцев", ordering="pets_total")
    def pets_count(self, obj: User) -> int:
        """Число питомцев пользователя"""
        return obj.pets_total
