from django.db.models import F
from django.views.generic import DetailView, ListView

from config.utils import DataMixin
from db.search import text_search
from pets.models import Pet
from rooms.models import Room
from src.constants import ALLOWED_SPECIES, MIN_AGE_MONTHS


class PetListView(DataMixin, ListView):
    """Список питомцев с поиском и фильтром «можно принять»"""

    model = Pet
    template_name = "pets/pet_list.html"
    context_object_name = "pets"
    paginate_by = None
    title_page = "Питомцы"

    def get_queryset(self):
        """Отфильтровать питомцев по допуску и поисковой строке"""
        self.only_accepted = self.request.GET.get("accepted") == "1"
        self.query = self.request.GET.get("q", "").strip()
        pets = Pet.objects.annotate(owner_name=F("owner__name")).order_by(
            "weight_kg", "name"
        )
        if self.only_accepted:
            pets = pets.filter(
                species__in=ALLOWED_SPECIES,
                age_months__gte=MIN_AGE_MONTHS,
                is_vaccinated=True,
            )
        if self.query:
            pets = pets.filter(text_search(self.query, "name", "owner__name"))
        return pets

    def get_context_data(self, **kwargs):
        """Добавить параметры фильтрации и поиска в контекст"""
        context = super().get_context_data(**kwargs)
        return self.get_mixin_context(
            context,
            only_accepted=self.only_accepted,
            query=self.query,
        )


class PetDetailView(DataMixin, DetailView):
    """Карточка питомца: владелец, допуск, подходящие места и история"""

    model = Pet
    template_name = "pets/pet_detail.html"
    context_object_name = "pet"
    pk_url_kwarg = "pet_id"

    def get_queryset(self):
        """Загрузить владельца питомца одним запросом"""
        return Pet.objects.select_related("owner")

    def get_context_data(self, **kwargs):
        """Добавить допуск, подходящие места и историю бронирований"""
        context = super().get_context_data(**kwargs)
        pet = self.object
        rooms = Room.objects.filter(size=pet.room_size).order_by(
            "price_per_night", "name"
        )
        bookings = pet.bookings.select_related("room").order_by("check_in")
        return self.get_mixin_context(
            context,
            title=pet.name,
            reason=pet.rejection_reason(),
            room_size=pet.room_size,
            rooms=rooms,
            bookings=bookings,
        )
