from django import forms
from django.contrib.auth import get_user_model
from django.contrib.auth.forms import AuthenticationForm, UserCreationForm

User = get_user_model()


class LoginForm(AuthenticationForm):
    """Форма входа пользователя на основе AuthenticationForm"""

    error_messages = {
        "invalid_login": "Неверное имя пользователя или пароль.",
        "inactive": "Учётная запись неактивна.",
    }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["username"].label = "Имя пользователя"
        self.fields["password"].label = "Пароль"
        for field in self.fields.values():
            field.widget.attrs.setdefault("class", "form-control")


class CustomUserCreationForm(UserCreationForm):
    """Форма регистрации нового пользователя с проверкой почты и пароля"""

    username = forms.CharField(
        label="Логин",
        widget=forms.TextInput(attrs={"class": "form-control"}),
    )
    name = forms.CharField(
        label="Имя для отображения",
        widget=forms.TextInput(attrs={"class": "form-control"}),
    )
    email = forms.EmailField(
        required=True,
        label="Электронная почта",
        widget=forms.EmailInput(attrs={"class": "form-control"}),
    )
    phone = forms.CharField(
        required=False,
        label="Телефон",
        widget=forms.TextInput(
            attrs={
                "class": "form-control",
                "placeholder": "+7 900 111 22 33",
            }
        ),
    )

    class Meta(UserCreationForm.Meta):
        model = User
        fields = ("username", "name", "email", "phone")

    field_order = [
        "username",
        "name",
        "email",
        "phone",
        "password1",
        "password2",
    ]

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["password1"].widget.attrs.setdefault(
            "class", "form-control"
        )
        self.fields["password2"].widget.attrs.setdefault(
            "class", "form-control"
        )

    def clean_email(self):
        """Проверить уникальность адреса электронной почты"""
        email = self.cleaned_data["email"].strip().lower()
        if email and User.objects.filter(email__iexact=email).exists():
            raise forms.ValidationError(
                "Этот адрес электронной почты уже используется."
            )
        return email

    def clean_password2(self):
        """Запретить пароль, совпадающий с именем пользователя"""
        password2 = self.cleaned_data.get("password2")
        username = self.cleaned_data.get("username")
        if username and password2 and username.lower() == password2.lower():
            raise forms.ValidationError(
                "Пароль не должен совпадать с именем пользователя."
            )
        return password2


class UserProfileForm(forms.ModelForm):
    """Форма редактирования профиля: имя, электронная почта и телефон"""

    class Meta:
        model = User
        fields = ("name", "email", "phone")
        labels = {
            "name": "Имя для отображения",
            "email": "Электронная почта",
            "phone": "Телефон",
        }
        widgets = {
            "name": forms.TextInput(attrs={"class": "form-control"}),
            "email": forms.EmailInput(attrs={"class": "form-control"}),
            "phone": forms.TextInput(attrs={"class": "form-control"}),
        }

    def clean_email(self):
        """Проверить, что адрес почты не занят другим пользователем"""
        email = self.cleaned_data["email"].strip().lower()
        if (
            email
            and User.objects.filter(email__iexact=email)
            .exclude(pk=self.instance.pk)
            .exists()
        ):
            raise forms.ValidationError(
                "Этот адрес электронной почты уже используется."
            )
        return email
