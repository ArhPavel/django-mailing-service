from django.contrib import admin
from users.models import CustomUser


@admin.register(CustomUser)
class CustomUserAdmin(admin.ModelAdmin):
    list_display = ('id', 'email', 'first_name', 'last_name', 'telephone', 'country', 'is_active', 'is_staff')
    search_fields = ('email', 'first_name', 'last_name', 'telephone')
    list_filter = ('is_active', 'is_staff', 'country')

