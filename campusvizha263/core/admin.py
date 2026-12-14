from django.contrib import admin
from .models import CustomUser, Event, Registration


@admin.register(CustomUser)
class CustomUserAdmin(admin.ModelAdmin):
    list_display = ['username', 'name', 'email', 'role', 'is_active', 'date_joined']
    list_filter = ['role', 'is_active']
    search_fields = ['username', 'email', 'name']


@admin.register(Event)
class EventAdmin(admin.ModelAdmin):
    list_display = ['name', 'category', 'type', 'price', 'date', 'organizer_name', 'status']
    list_filter = ['status', 'category', 'type']
    search_fields = ['name', 'organizer_name']
    list_editable = ['status']


@admin.register(Registration)
class RegistrationAdmin(admin.ModelAdmin):
    list_display = ['student', 'event', 'dept', 'reg_no', 'status', 'registered_at']
    list_filter = ['status']
    search_fields = ['student__username', 'event__name']
    list_editable = ['status']
