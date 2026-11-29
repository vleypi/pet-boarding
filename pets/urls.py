from django.urls import path

from pets import views

app_name = "pets"

urlpatterns = [
    path("", views.PetListView.as_view(), name="list"),
    path("<int:pet_id>/", views.PetDetailView.as_view(), name="detail"),
]
