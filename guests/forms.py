from django import forms
from .models import Guest


class GuestForm(forms.ModelForm):
    class Meta:
        model = Guest
        fields = [
            "event",
            "full_name",
            "phone",
            "email",
            "group",
            "plus_ones",
            "rsvp_status",
            "meal_preference",
            "notes",
        ]
        widgets = {
            "notes": forms.Textarea(attrs={"rows": 2}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for field in self.fields.values():
            css = "form-select" if isinstance(field.widget, forms.Select) else "form-control"
            field.widget.attrs["class"] = css


class PublicRSVPForm(forms.ModelForm):
    class Meta:
        model = Guest
        fields = ["rsvp_status", "plus_ones", "meal_preference"]
        widgets = {
            "rsvp_status": forms.Select(attrs={"class": "form-select"}),
            "plus_ones": forms.NumberInput(attrs={"class": "form-control", "min": 0}),
            "meal_preference": forms.TextInput(
                attrs={
                    "class": "form-control",
                    "placeholder": "e.g., Regular Veg, Jain, Non-Veg",
                }
            ),
        }
