from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.exceptions import PermissionDenied
from django.db.models import Q
from django.shortcuts import get_object_or_404, redirect, render
from .forms import VendorForm, VendorServiceForm
from .models import Vendor


def _can_manage_vendor(user, vendor: Vendor) -> bool:
    return bool(user.is_superuser or user.is_staff or vendor.owner_id == user.id)


@login_required
def vendor_list(request):
    query = request.GET.get("q", "").strip()
    category = request.GET.get("category", "").strip()
    only_mine = request.GET.get("mine", "").strip() == "1"

    vendors = Vendor.objects.prefetch_related("services").filter(
        Q(is_active=True) | Q(owner=request.user)
    )
    if only_mine:
        vendors = vendors.filter(owner=request.user)
    if query:
        vendors = vendors.filter(
            Q(business_name__icontains=query)
            | Q(city__icontains=query)
            | Q(contact_person__icontains=query)
        )
    if category:
        vendors = vendors.filter(category=category)

    vendors = vendors.distinct().order_by("-rating", "business_name")

    return render(
        request,
        "vendors/vendor_list.html",
        {
            "vendors": vendors,
            "categories": Vendor.Category.choices,
            "selected_category": category,
            "search_query": query,
            "only_mine": only_mine,
        },
    )


@login_required
def vendor_create(request):
    if request.method == "POST":
        form = VendorForm(request.POST)
        if form.is_valid():
            vendor = form.save(commit=False)
            vendor.owner = request.user
            vendor.save()
            messages.success(request, f"Vendor '{vendor.business_name}' added.")
            return redirect("vendor_detail", pk=vendor.pk)
    else:
        form = VendorForm()
    return render(request, "vendors/vendor_form.html", {"form": form})


@login_required
def vendor_detail(request, pk):
    vendor = get_object_or_404(Vendor.objects.prefetch_related("services"), pk=pk)
    can_manage = _can_manage_vendor(request.user, vendor)
    service_form = VendorServiceForm()

    if request.method == "POST":
        if not can_manage:
            messages.error(request, "Only the vendor owner or admin can add services.")
            raise PermissionDenied("You do not have permission to modify this vendor.")

        service_form = VendorServiceForm(request.POST)
        if service_form.is_valid():
            service = service_form.save(commit=False)
            service.vendor = vendor
            service.save()
            messages.success(request, f"Service '{service.name}' added to {vendor.business_name}.")
            return redirect("vendor_detail", pk=vendor.pk)

    return render(
        request,
        "vendors/vendor_detail.html",
        {
            "vendor": vendor,
            "services": vendor.services.all(),
            "service_form": service_form,
            "can_manage": can_manage,
        },
    )
