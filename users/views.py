from django.contrib import messages
from django.contrib.auth import get_user_model
from django.contrib.auth.mixins import LoginRequiredMixin
from django.urls import reverse_lazy
from django.views.generic import CreateView, TemplateView, UpdateView

from config.utils import DataMixin
from users.forms import CustomUserCreationForm, UserProfileForm

User = get_user_model()


class RegisterView(DataMixin, CreateView):
    """Регистрация нового пользователя"""

    form_class = CustomUserCreationForm
    template_name = "registration/register.html"
    success_url = reverse_lazy("users:register_done")
    title_page = "Регистрация"


class RegisterDoneView(DataMixin, TemplateView):
    """Страница подтверждения успешной регистрации"""

    template_name = "registration/register_done.html"
    title_page = "Регистрация завершена"


class ProfileUpdateView(LoginRequiredMixin, DataMixin, UpdateView):
    """Просмотр и редактирование профиля текущего пользователя"""

    model = User
    form_class = UserProfileForm
    template_name = "registration/profile.html"
    success_url = reverse_lazy("users:profile")
    title_page = "Мой профиль"

    def get_object(self, queryset=None):
        """Возвращать учётную запись текущего авторизованного пользователя"""
        return self.request.user

    def form_valid(self, form):
        """Сохранить профиль и вывести сообщение об успешном обновлении"""
        response = super().form_valid(form)
        messages.success(self.request, "Данные профиля сохранены")
        return response
