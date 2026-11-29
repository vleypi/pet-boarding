from django.urls import path

from rooms import views

app_name = "rooms"

urlpatterns = [
    path("", views.RoomListView.as_view(), name="list"),
    path("available/", views.available_rooms, name="available"),
    path("<slug:slug>/", views.RoomDetailView.as_view(), name="detail"),
    path(
        "<slug:slug>/photo/",
        views.RoomPhotoUpdateView.as_view(),
        name="photo",
    ),
]
