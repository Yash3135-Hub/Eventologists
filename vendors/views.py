from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.db.models import Q
from django.shortcuts import get_object_or_404, redirect, render
from .forms import VendorForm, VendorServiceForm
from .models import Vendor


@login_required
def vendor_list(request):
    query = request.GET.get("q", "").strip()
    category = request.GET.get("category", "").strip()

    vendors = Vendor.objects.prefetch_related("services").filter(is_active=True)
    if query:
        vendors = vendors.filter(
            Q(business_name__icontains=query)
            | Q(city__icontains=query)
            | Q(contact_person__icontains=query)
        )
    if category:
        vendors = vendors.filter(category=category)

    return render(
        request,
        "vendors/vendor_list.html",
        {
            "vendors": vendors,
            "categories": Vendor.Category.choices,
            "selected_category": category,
            "search_query": query,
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
    service_form = VendorServiceForm()

    if request.method == "POST":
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
        },
    )