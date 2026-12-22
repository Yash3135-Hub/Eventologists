from decimal import Decimal
from django import forms
from .models import Payment, VendorBooking


class VendorBookingForm(forms.ModelForm):
    allow_conflict_override = forms.BooleanField(
        required=False,
        label="Proceed despite venue/vendor conflict",
    )

    class Meta:
        model = VendorBooking
        fields = [
            "event",
            "vendor",
            "service",
            "quantity",
            "agreed_amount",
            "advance_paid",
            "status",
            "notes",
        ]
        widgets = {
            "notes": forms.Textarea(attrs={"rows": 2}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for name, field in self.fields.items():
            if name == "allow_conflict_override":
                field.widget.attrs["class"] = "form-check-input"
                continue
            css = "form-select" if isinstance(field.widget, forms.Select) else "form-control"
            field.widget.attrs["class"] = css

    def clean(self):
        cleaned_data = super().clean()
        agreed = cleaned_data.get("agreed_amount")
        advance = cleaned_data.get("advance_paid")
        if agreed is not None and advance is not None and advance > agreed:
            self.add_error("advance_paid", "Advance paid agreed amount se zyada nahi ho sakta.")
        return cleaned_data


class PaymentForm(forms.ModelForm):
    class Meta:
        model = Payment
        fields = ["amount", "payment_date", "mode", "reference_no", "notes"]
        widgets = {
            "amount": forms.NumberInput(
                attrs={"class": "form-control", "step": "0.01", "min": "0.01"}
            ),
            "payment_date": forms.DateInput(attrs={"class": "form-control", "type": "date"}),
            "mode": forms.Select(attrs={"class": "form-select"}),
            "reference_no": forms.TextInput(
                attrs={"class": "form-control", "placeholder": "UTR / Receipt No."}
            ),
            "notes": forms.Textarea(
                attrs={"class": "form-control", "rows": 2, "placeholder": "Optional note"}
            ),
        }

    def __init__(self, *args, booking=None, **kwargs):
        self.booking = booking
        super().__init__(*args, **kwargs)

    def clean_amount(self):
        amount = self.cleaned_data.get("amount")
        if amount is None or amount <= Decimal("0.00"):
            raise forms.ValidationError("Installment amount 0 se zyada hona chahiye.")

        if self.booking is not None:
            already_paid = sum(
                (p.amount for p in self.booking.payments.all()), Decimal("0.00")
            )
            if already_paid + amount > self.booking.agreed_amount:
                remaining = self.booking.agreed_amount - already_paid
                raise forms.ValidationError(
                    f"Amount agreed limit se zyada hai. Maximum payable balance ₹{remaining} hai."
                )
        return amount
