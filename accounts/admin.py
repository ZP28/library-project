from django.contrib import admin
from django.contrib.auth.admin import UserAdmin
from .models import User


@admin.register(User)
class CustomUserAdmin(UserAdmin):
    fieldsets = UserAdmin.fieldsets + (
        ('نقش در کتابخانه', {'fields': ('role',)}),
    )
    add_fieldsets = UserAdmin.add_fieldsets + (
        ('نقش در کتابخانه', {'fields': ('role',)}),
    )
    list_display = ('username', 'email', 'role', 'is_staff')