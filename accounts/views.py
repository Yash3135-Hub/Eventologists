from django.contrib import messages
from django.contrib.auth import login
from django.shortcuts import redirect, render
from .forms import RegisterForm
from .models import UserProfile


def register_view(request):
    if request.user.is_authenticated:
        return redirect("event_list")

    if request.method == "POST":
        form = RegisterForm(request.POST)
        if form.is_valid():
            user = form.save()
            UserProfile.objects.create(
                user=user,
                role=form.cleaned_data["role"],
                phone=form.cleaned_data.get("phone", ""),
            )
            login(request, user)
            messages.success(request, "Welcome to Eventologists! Your account is ready.")
            return redirect("event_list")
    else:
        form = RegisterForm()

    return render(request, "accounts/register.html", {"form": form})