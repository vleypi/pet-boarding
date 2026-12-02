def navigation_context(request):
    """Переменные навигации с учётом прав текущего пользователя"""
    return {
        "is_manager": (
            request.user.is_authenticated
            and request.user.has_perm("bookings.change_booking")
        ),
    }
