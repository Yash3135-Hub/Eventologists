from django.urls import path
from . import views

urlpatterns = [
    path("", views.event_list, name="event_list"),
    path("create/", views.event_create, name="event_create"),
    path("<int:pk>/", views.event_detail, name="event_detail"),
    path("<int:pk>/edit/", views.event_update, name="event_update"),
    path("<int:pk>/tasks/<int:task_pk>/toggle/", views.toggle_task, name="toggle_task"),
]