from django import forms
from django.contrib.auth.forms import UserCreationForm
from django.contrib.auth.models import User
from .models import UserProfile


class RegisterForm(UserCreationForm):
    email = forms.EmailField(required=True)
    first_name = forms.CharField(max_length=80, required=True)
    last_name = forms.CharField(max_length=80, required=False)
    role = forms.ChoiceField(
        choices=[
            (UserProfile.Role.CLIENT, "Client (Organizing an Event)"),
            (UserProfile.Role.PLANNER, "Event Planner / Coordinator"),
            (UserProfile.Role.VENDOR, "Vendor / Service Provider"),
        ]
    )
    phone = forms.CharField(max_length=20, required=False)

    class Meta:
        model = User
        fields = ("username", "first_name", "last_name", "email", "role", "phone")

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for field in self.fields.values():
            field.widget.attrs["class"] = "form-control"