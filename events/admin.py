from django.contrib import admin
from .models import Event, EventTask


class EventTaskInline(admin.TabularInline):
    model = EventTask
    extra = 1


@admin.register(Event)
class EventAdmin(admin.ModelAdmin):
    list_display = ("title", "event_type", "event_date", "venue_name", "estimated_guests", "estimated_budget", "status")
    list_filter = ("status", "event_type", "event_date")
    search_fields = ("title", "venue_name", "client__username")
    inlines = [EventTaskInline]


@admin.register(EventTask)
class EventTaskAdmin(admin.ModelAdmin):
    list_display = ("title", "event", "priority", "due_date", "is_completed")
    list_filter = ("is_completed", "priority")
    search_fields = ("title", "event__title")