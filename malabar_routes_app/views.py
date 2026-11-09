from functools import wraps

from django.contrib import messages
from django.contrib.auth import authenticate, login, logout
from django.contrib.auth.decorators import login_required
from django.core.paginator import Paginator
from django.db.models.functions import Lower
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from django.db.models import Q
from urllib.parse import quote
from django.conf import settings
from django.core.mail import send_mail
from django.http import JsonResponse
from django.utils.dateparse import parse_date
from django.views.decorators.http import require_POST
from django.utils.datastructures import MultiValueDict
from .forms import (
    BlogForm,
    CategoryForm,
    DestinationForm,
    TestimonialForm,
    TourPackageForm,
    ActivityForm,
)

from .models import (
    Blog,
    BookingEnquiry,
    Category,
    ContactMessage,
    Destination,
    GalleryImage,
    Testimonial,
    TourPackage,
    Activity,
    DestinationImage

)



# ============================================================
# ADMIN ACCESS DECORATOR
# ============================================================

def admin_required(view_func):

    @wraps(view_func)
    @login_required(login_url="admin_login")
    def wrapper(request, *args, **kwargs):

        if not request.user.is_staff:
            messages.error(
                request,
                "You do not have permission to access the admin dashboard."
            )

            logout(request)

            return redirect("admin_login")

        return view_func(
            request,
            *args,
            **kwargs
        )

    return wrapper


# ============================================================
# ADMIN LOGIN
# ============================================================

def admin_login(request):

    # Already logged in as an admin
    if request.user.is_authenticated:

        if request.user.is_staff:
            return redirect("admin_dashboard")

        logout(request)


    if request.method == "POST":

        username = request.POST.get(
            "username",
            ""
        ).strip()

        password = request.POST.get(
            "password",
            ""
        )


        # Required fields
        if not username or not password:

            messages.error(
                request,
                "Username and password are required."
            )

            return render(
                request,
                "authenticate/login.html",
            )


        # Authenticate
        user = authenticate(
            request,
            username=username,
            password=password,
        )


        if user is not None and user.is_staff:

            login(
                request,
                user
            )

            messages.success(
                request,
                f"Welcome back, {user.username}!"
            )

            return redirect(
                "admin_dashboard"
            )


        messages.error(
            request,
            "Invalid username, password, or unauthorized access."
        )


    return render(
        request,
        "authenticate/login.html",
    )


# ============================================================
# ADMIN LOGOUT
# ============================================================

@admin_required
def admin_logout(request):

    logout(request)

    messages.success(
        request,
        "You have been logged out successfully."
    )

    return redirect(
        "admin_login"
    )






# ============================================================
# ADMIN DASHBOARD
# ============================================================

@admin_required
def admin_dashboard(request):

    now = timezone.now()

    month_start = now.replace(
        day=1,
        hour=0,
        minute=0,
        second=0,
        microsecond=0,
    )


    # ========================================================
    # STATISTICS
    # ========================================================

    stats = {

        "total_packages":
            TourPackage.objects.count(),

        "total_destinations":
            Destination.objects.count(),

        "total_blogs":
            Blog.objects.count(),

        "blogs_this_month":
            Blog.objects.filter(
                created_at__gte=month_start
            ).count(),

        "total_gallery":
            GalleryImage.objects.count(),

        "total_testimonials":
            Testimonial.objects.count(),

        "total_contacts":
            ContactMessage.objects.count(),

        "total_enquiries":
            BookingEnquiry.objects.count(),
    }


    # ========================================================
    # RECENT DATA
    # ========================================================

    recent_packages = (
        TourPackage.objects
        .order_by("-created_at")[:5]
    )

    recent_destinations = (
        Destination.objects
        .order_by("-created_at")[:5]
    )

    recent_blogs = (
        Blog.objects
        .order_by("-created_at")[:5]
    )

    recent_contacts = (
        ContactMessage.objects
        .order_by("-created_at")[:5]
    )

    recent_enquiries = (
        BookingEnquiry.objects
        .order_by("-created_at")[:5]
    )


    context = {

        "stats": stats,

        "recent_packages":
            recent_packages,

        "recent_destinations":
            recent_destinations,

        "recent_blogs":
            recent_blogs,

        "recent_contacts":
            recent_contacts,

        "recent_enquiries":
            recent_enquiries,
    }


    return render(
        request,
        "admin_pages/dashboard.html",
        context,
    )





# ============================================================
# BLOGS
# ============================================================

@admin_required
def admin_blog_list(request):

    blogs = Paginator(
        Blog.objects.order_by("-created_at"),
        10,
    ).get_page(
        request.GET.get("page")
    )

    return render(
        request,
        "admin_pages/blog_list.html",
        {
            "blogs": blogs,
        },
    )


@admin_required
def blog_create(request):

    form = BlogForm(
        request.POST or None,
        request.FILES or None,
    )

    if form.is_valid():

        form.save()

        messages.success(
            request,
            "Blog created successfully."
        )

        return redirect(
            "admin_blog_list"
        )

    return render(
        request,
        "admin_pages/create_blog.html",
        {
            "form": form,
        },
    )


@admin_required
def blog_update(request, pk):

    blog = get_object_or_404(
        Blog,
        pk=pk,
    )

    form = BlogForm(
        request.POST or None,
        request.FILES or None,
        instance=blog,
    )

    if form.is_valid():

        form.save()

        messages.success(
            request,
            "Blog updated successfully."
        )

        return redirect(
            "admin_blog_list"
        )

    return render(
        request,
        "admin_pages/create_blog.html",
        {
            "form": form,
            "blog": blog,
        },
    )


@admin_required
def blog_delete(request, pk):

    blog = get_object_or_404(
        Blog,
        pk=pk,
    )

    if request.method == "POST":

        blog.delete()

        messages.success(
            request,
            "Blog deleted successfully."
        )

    return redirect(
        "admin_blog_list"
    )





# ============================================================
# TOUR PACKAGES
# ============================================================

@admin_required
def admin_package_list(request):

    packages = Paginator(
        TourPackage.objects.order_by("-created_at"),
        10,
    ).get_page(
        request.GET.get("page")
    )

    return render(
        request,
        "admin_pages/package_list.html",
        {
            "packages": packages,
        },
    )


@admin_required
def package_create(request):

    form = TourPackageForm(
        request.POST or None,
        request.FILES or None,
    )

    if form.is_valid():

        form.save()

        messages.success(
            request,
            "Tour package created successfully."
        )

        return redirect(
            "admin_package_list"
        )

    return render(
        request,
        "admin_pages/create_package.html",
        {
            "form": form,
        },
    )


@admin_required
def package_update(request, pk):

    package = get_object_or_404(
        TourPackage,
        pk=pk,
    )

    form = TourPackageForm(
        request.POST or None,
        request.FILES or None,
        instance=package,
    )

    if form.is_valid():

        form.save()

        messages.success(
            request,
            "Tour package updated successfully."
        )

        return redirect(
            "admin_package_list"
        )

    return render(
        request,
        "admin_pages/create_package.html",
        {
            "form": form,
            "package": package,
        },
    )


@admin_required
def package_delete(request, pk):

    package = get_object_or_404(
        TourPackage,
        pk=pk,
    )

    if request.method == "POST":

        package.delete()

        messages.success(
            request,
            "Tour package deleted successfully."
        )

    return redirect(
        "admin_package_list"
    )




# ============================================================
# DESTINATIONS
# ============================================================

@admin_required
def admin_destination_list(request):

    destinations = Paginator(
        Destination.objects.order_by("-created_at"),
        10,
    ).get_page(
        request.GET.get("page")
    )

    return render(
        request,
        "admin_pages/destination_list.html",
        {
            "destinations": destinations,
        },
    )


# ============================================================
# DESTINATIONS
# ============================================================

def _split_hero_and_extras(request):
    """First uploaded file = hero image, the rest = extra images."""
    files = request.FILES.getlist("image")
    hero_files = MultiValueDict({"image": files[:1]}) if files else None
    return hero_files, files[1:]


def _save_extra_destination_images(destination, extras):
    for f in extras:
        DestinationImage.objects.create(
            destination=destination,
            image=f,
        )


@admin_required
def destination_create(request):

    hero_files, extras = _split_hero_and_extras(request)

    form = DestinationForm(
        request.POST or None,
        hero_files,
    )

    if form.is_valid():

        destination = form.save()

        _save_extra_destination_images(destination, extras)

        messages.success(
            request,
            "Destination created successfully."
        )

        return redirect(
            "admin_destination_list"
        )

    return render(
        request,
        "admin_pages/create_destination.html",
        {
            "form": form,
        },
    )


@admin_required
def destination_update(request, pk):

    destination = get_object_or_404(
        Destination,
        pk=pk,
    )

    hero_files, extras = _split_hero_and_extras(request)

    form = DestinationForm(
        request.POST or None,
        hero_files,
        instance=destination,
    )

    if form.is_valid():

        form.save()

        # Remove extra images the admin ticked
        delete_ids = request.POST.getlist("delete_images")
        if delete_ids:
            for img in DestinationImage.objects.filter(
                destination=destination,
                pk__in=delete_ids,
            ):
                img.delete()

        _save_extra_destination_images(destination, extras)

        messages.success(
            request,
            "Destination updated successfully."
        )

        return redirect(
            "admin_destination_list"
        )

    return render(
        request,
        "admin_pages/create_destination.html",
        {
            "form": form,
            "destination": destination,
        },
    )
@admin_required
def destination_delete(request, pk):

    destination = get_object_or_404(
        Destination,
        pk=pk,
    )

    if request.method == "POST":

        destination.delete()

        messages.success(
            request,
            "Destination deleted successfully."
        )

    return redirect(
        "admin_destination_list"
    )





# ============================================================
# GALLERY
# ============================================================

@admin_required
def gallery_images(request):

    categories = (
        Category.objects
        .prefetch_related("images")
        .order_by("name")
    )

    return render(
        request,
        "admin_pages/image_list.html",
        {
            "categories": categories,
        },
    )


@admin_required
def add_image(request):

    categories = Category.objects.order_by(
        "name"
    )

    if request.method == "POST":

        category_id = request.POST.get(
            "category"
        )

        files = request.FILES.getlist(
            "images"
        )

        if not category_id:

            messages.error(
                request,
                "Please select a category."
            )

            return render(
                request,
                "admin_pages/add_image.html",
                {
                    "categories": categories,
                },
            )


        category = get_object_or_404(
            Category,
            pk=category_id,
        )


        if not files:

            messages.error(
                request,
                "Please select at least one image."
            )

            return render(
                request,
                "admin_pages/add_image.html",
                {
                    "categories": categories,
                },
            )


        for image_file in files:

            GalleryImage.objects.create(
                category=category,
                title=image_file.name,
                image=image_file,
            )


        messages.success(
            request,
            "Gallery images uploaded successfully."
        )

        return redirect(
            "list_image"
        )


    return render(
        request,
        "admin_pages/add_image.html",
        {
            "categories": categories,
        },
    )


@admin_required
def delete_image(request, image_id):

    image = get_object_or_404(
        GalleryImage,
        pk=image_id,
    )

    if request.method == "POST":

        image.delete()

        messages.success(
            request,
            "Gallery image deleted successfully."
        )

    return redirect(
        "list_image"
    )





# ============================================================
# CATEGORIES
# ============================================================

@admin_required
def category_list(request):

    categories = Category.objects.order_by(
        Lower("name")
    )

    return render(
        request,
        "admin_pages/category_list.html",
        {
            "categories": categories,
        },
    )


@admin_required
def add_category(request):

    form = CategoryForm(
        request.POST or None
    )

    if form.is_valid():

        form.save()

        messages.success(
            request,
            "Category added successfully."
        )

        return redirect(
            "category_list"
        )

    return render(
        request,
        "admin_pages/add_category.html",
        {
            "form": form,
        },
    )


@admin_required
def update_category(request, pk):

    category = get_object_or_404(
        Category,
        pk=pk,
    )

    form = CategoryForm(
        request.POST or None,
        instance=category,
    )

    if form.is_valid():

        form.save()

        messages.success(
            request,
            "Category updated successfully."
        )

        return redirect(
            "category_list"
        )

    return render(
        request,
        "admin_pages/add_category.html",
        {
            "form": form,
            "category": category,
        },
    )


@admin_required
def delete_category(request, pk):

    category = get_object_or_404(
        Category,
        pk=pk,
    )

    if request.method == "POST":

        category.delete()

        messages.success(
            request,
            "Category deleted successfully."
        )

    return redirect(
        "category_list"
    )






# ============================================================
# TESTIMONIALS
# ============================================================

@admin_required
def testimonial_list(request):

    testimonials = Paginator(
        Testimonial.objects.order_by("-created_at"),
        10,
    ).get_page(
        request.GET.get("page")
    )

    return render(
        request,
        "admin_pages/review_list.html",
        {
            "testimonials": testimonials,
        },
    )


@admin_required
def testimonial_create(request):

    form = TestimonialForm(
        request.POST or None,
        request.FILES or None,
    )

    if form.is_valid():

        form.save()

        messages.success(
            request,
            "Testimonial created successfully."
        )

        return redirect(
            "review_list"
        )

    return render(
        request,
        "admin_pages/create_review.html",
        {
            "form": form,
        },
    )


@admin_required
def testimonial_update(request, pk):

    testimonial = get_object_or_404(
        Testimonial,
        pk=pk,
    )

    form = TestimonialForm(
        request.POST or None,
        request.FILES or None,
        instance=testimonial,
    )

    if form.is_valid():

        form.save()

        messages.success(
            request,
            "Testimonial updated successfully."
        )

        return redirect(
            "review_list"
        )

    return render(
        request,
        "admin_pages/create_review.html",
        {
            "form": form,
            "testimonial": testimonial,
        },
    )


@admin_required
def testimonial_delete(request, pk):

    testimonial = get_object_or_404(
        Testimonial,
        pk=pk,
    )

    if request.method == "POST":

        testimonial.delete()

        messages.success(
            request,
            "Testimonial deleted successfully."
        )

    return redirect(
        "review_list"
    )




# ============================================================
# CONTACT MESSAGES
# ============================================================

@admin_required
def view_contacts(request):

    contacts = Paginator(
        ContactMessage.objects.order_by("-created_at"),
        10,
    ).get_page(
        request.GET.get("page")
    )

    return render(
        request,
        "admin_pages/view_contacts.html",
        {
            "contacts": contacts,
        },
    )


@admin_required
def delete_contact(request, pk):

    contact = get_object_or_404(
        ContactMessage,
        pk=pk,
    )

    if request.method == "POST":

        contact.delete()

        messages.success(
            request,
            "Contact message deleted successfully."
        )

    return redirect(
        "view_contacts"
    )




# ============================================================
# BOOKING ENQUIRIES
# ============================================================

@admin_required
def admin_enquiry_list(request):

    enquiries = Paginator(
        BookingEnquiry.objects.order_by("-created_at"),
        10,
    ).get_page(
        request.GET.get("page")
    )

    return render(
        request,
        "admin_pages/enquiry_list.html",
        {
            "enquiries": enquiries,
        },
    )


@admin_required
def admin_enquiry_delete(request, pk):

    enquiry = get_object_or_404(
        BookingEnquiry,
        pk=pk,
    )

    if request.method == "POST":

        enquiry.delete()

        messages.success(
            request,
            "Booking enquiry deleted successfully."
        )

    return redirect(
        "admin_enquiry_list"
    )


@admin_required
def admin_activity_list(request):
 
    query = request.GET.get("q", "").strip()
 
    activities = Activity.objects.all()
 
    if query:
        activities = activities.filter(
            Q(title__icontains=query)
            | Q(description__icontains=query)
        )
 
    page_obj = Paginator(
        activities,
        10,
    ).get_page(
        request.GET.get("page")
    )
 
    return render(
        request,
        "admin_pages/activity_list.html",
        {
            "activities": page_obj,
            "query": query,
        },
    )
 
 
@admin_required
def activity_detail(request, slug):
 
    activity = get_object_or_404(
        Activity,
        slug=slug,
    )
 
    return render(
        request,
        "admin_pages/activity_detail.html",
        {
            "activity": activity,
        },
    )
 
 
@admin_required
def activity_create(request):
 
    form = ActivityForm(
        request.POST or None,
        request.FILES or None,
    )
 
    if form.is_valid():
 
        form.save()
 
        messages.success(
            request,
            "Activity created successfully."
        )
 
        return redirect(
            "admin_activity_list"
        )
 
    return render(
        request,
        "admin_pages/activity_form.html",
        {
            "form": form,
        },
    )
 
 
@admin_required
def activity_update(request, slug):
 
    activity = get_object_or_404(
        Activity,
        slug=slug,
    )
 
    form = ActivityForm(
        request.POST or None,
        request.FILES or None,
        instance=activity,
    )
 
    if form.is_valid():
 
        form.save()
 
        messages.success(
            request,
            "Activity updated successfully."
        )
 
        return redirect(
            "admin_activity_list"
        )
 
    return render(
        request,
        "admin_pages/activity_form.html",
        {
            "form": form,
            "activity": activity,
        },
    )
 
 
@admin_required
def activity_delete(request, slug):
 
    activity = get_object_or_404(
        Activity,
        slug=slug,
    )
 
    if request.method == "POST":
 
        activity.delete()
 
        messages.success(
            request,
            "Activity deleted successfully."
        )
 
    return redirect(
        "admin_activity_list"
    )
 











#frontends

def home(request):
    return render(request, "frontends/home.html", {
        "destinations": Destination.objects.order_by("-created_at"),
        "recent_activities": Activity.objects.order_by("-created_at")[:3],
        "featured_packages": TourPackage.objects.order_by("-created_at"),
        "testimonials": Testimonial.objects.order_by("-created_at"),
        "blogs"       : Blog.objects.order_by("-created_at")[:2],
    })
def about(request):
    return render(request, 'frontends/about.html', {
        'featured_packages': TourPackage.objects.all(),   # same query as home view
        'testimonials': Testimonial.objects.all(),    # same query as home view
    })

def activities(request):
    items = Activity.objects.all()  # Meta ordering (order, -created_at) applies
    return render(request, "frontends/activities.html", {"activities": items})

from django.shortcuts import render, get_object_or_404
from .models import Activity

def activity_detail(request, slug):
    activity = get_object_or_404(Activity, slug=slug)
    other_activities = Activity.objects.exclude(pk=activity.pk)
    return render(request, 'frontends/activity_detail.html', {
        'activity': activity,
        'other_activities': other_activities,
    })
import re
from decimal import Decimal, InvalidOperation

from django.utils.html import strip_tags
from django.utils.text import slugify

# the place list and regex from your package_tags.py
from .templatetags.package_tags import _PLACES_RE, _PLACES_SORTED


# ============================================================
# PACKAGE FILTER HELPERS (price, location, days)
# ============================================================

# ---------- PRICE: model field AND description are BOTH read ----------
PRICE_FIELDS = ("price", "starting_price", "offer_price", "cost", "amount")   # add your field name if different

# prices written inside the description:  ₹12,500   Rs. 9999   INR 15000   12500/-
PRICE_RE = re.compile(
    r"(?:₹|rs\.?|inr)\s*(\d[\d,]*(?:\.\d+)?)|(\d[\d,]*)\s*/-",
    re.I,
)

# smallest number in the description that counts as a package price
# (ignores things like "Rs 500 extra" or "Rs 1000 advance")
MIN_DESCRIPTION_PRICE = 3000


def _to_number(value):
    try:
        n = Decimal(str(value).replace(",", "").strip())
    except (InvalidOperation, ValueError, TypeError):
        return None
    return int(n) if n > 0 else None


def _package_prices(p, text):
    """Every price found for a package: the model field(s) AND the description."""
    found = []

    # 1) model field(s)
    for name in PRICE_FIELDS:
        n = _to_number(getattr(p, name, None))
        if n:
            found.append(n)

    # 2) prices written in the description
    for m in PRICE_RE.finditer(text):
        n = _to_number(m.group(1) or m.group(2))
        if n and n >= MIN_DESCRIPTION_PRICE:
            found.append(n)

    return sorted(set(found))


# ---------- LOCATION: package location tag first, description as fallback ----------
LOCATION_FIELDS = ("location", "locations", "destination", "place")   # add your field name if different

_LOC_SPLIT = re.compile(
    r"\s*(?:,|/|&|\||;|•|·|→|->|–|—|\s-\s|\s+to\s+|\s+and\s+)\s*",
    re.I,
)

# lower-case -> proper spelling from your PLACES list (fixes capitalisation)
_CANON = {p.lower(): p for p in _PLACES_SORTED}


def _tag_values(p):
    """Text values of the location tag (works for a text field, ForeignKey or ManyToMany)."""
    values = []
    for name in LOCATION_FIELDS:
        raw = getattr(p, name, None)
        if not raw:
            continue
        if hasattr(raw, "all"):                       # ManyToMany
            values += [str(x) for x in raw.all()]
        else:
            values.append(str(raw))
    return values


def _package_locations(p, text):
    found = []

    # 1) the location tag (can hold several places: "Munnar, Thekkady")
    for value in _tag_values(p):
        for part in _LOC_SPLIT.split(value):
            part = part.strip(" .:-")
            if 2 <= len(part) <= 40 and part.lower() != "kerala":
                found.append(_CANON.get(part.lower(), part))

    # 2) no tag -> every known place mentioned in the description
    if not found:
        for m in _PLACES_RE.finditer(text):
            found.append(_CANON.get(m.group(1).lower(), m.group(1)))

    # unique, keep order
    seen, out = set(), []
    for l in found:
        if l.lower() not in seen:
            seen.add(l.lower())
            out.append(l)
    return out


# ---------- DAYS (from duration, e.g. "5 Days / 4 Nights") ----------
def _package_days(p):
    d = str(getattr(p, "duration", "") or "")
    m = re.search(r"(\d+)\s*days?", d, re.I)
    if m:
        return int(m.group(1))
    m = re.search(r"(\d+)\s*nights?", d, re.I)
    if m:
        return int(m.group(1)) + 1
    m = re.search(r"\d+", d)
    return int(m.group(0)) if m else None


# ============================================================
# PACKAGES PAGE
# ============================================================
# ---------- BUDGET brackets (matched against the package's lowest price) ----------
BUDGET_RANGES = [
    # (value, label, min_inclusive, max_exclusive)
    ("under-10000", "Under ₹10,000",     0,      10000),
    ("10000-20000", "₹10,000 – ₹20,000", 10000,  20000),
    ("20000-30000", "₹20,000 – ₹30,000", 20000,  30000),
    ("30000-50000", "₹30,000 – ₹50,000", 30000,  50000),
    ("above-50000", "Above ₹50,000",     50000,  None),
]


def _budget_key(price):
    """Return the bracket value (e.g. '10000-20000') for a price, or '' if none."""
    if not price:
        return ""
    for value, _label, lo, hi in BUDGET_RANGES:
        if price >= lo and (hi is None or price < hi):
            return value
    return ""


import math
# ============================================================
# PACKAGES PAGE
# ============================================================
def packages(request):
    items = TourPackage.objects.order_by("-created_at")

    grouped = {}
    other = []
    days_set = set()

    for p in items:
        text = strip_tags(f"{p.card_description or ''} {p.description or ''}")

        prices = _package_prices(p, text)
        days = _package_days(p)

        # lowest price, shown on the card ("From ₹ ...") and used by the
        # price slider (data-price)
        p.f_price = prices[0] if prices else ""
        # used by the filter JS (data-days)
        p.f_days = days or ""

        if days:
            days_set.add(days)

        # ---- group by category (= destination) ----
        name = " ".join((p.category or "").split())
        if not name:
            other.append(p)
            continue
        group = grouped.setdefault(
            name.lower(),
            {"value": slugify(name), "label": name, "packages": []},
        )
        group["packages"].append(p)

    groups = sorted(grouped.values(), key=lambda g: g["label"].lower())
    if other:
        groups.append({"value": "other", "label": "Other Packages", "packages": other})

    # ?category=south-kerala -> only PRE-FILLS the Destination filter.
    # The groups are NOT cut, so the user can still tick more destinations.
    selected = request.GET.get("category", "").strip()

    # ---- filter options for the filter bar ----
    filter_districts = [
        {"value": g["value"], "label": g["label"], "count": len(g["packages"])}
        for g in groups
    ]
    filter_days = sorted(days_set)

    # ---- price slider: 0 up to the highest package price, rounded up to the next 5,000 ----
    all_prices = [p.f_price for g in groups for p in g["packages"] if p.f_price]
    price_max = int(math.ceil(max(all_prices) / 5000.0) * 5000) if all_prices else 100000

    return render(request, "frontends/packages.html", {
        "groups": groups,
        "selected": selected,
        "filter_districts": filter_districts,   # name kept so the template keeps working
        "filter_days": filter_days,
        "price_max": price_max,
        "price_step": 500,
    })
def package_detail(request, slug):
    package = get_object_or_404(TourPackage, slug=slug)
    others = TourPackage.objects.exclude(pk=package.pk).order_by("-created_at")

    current = " ".join((package.category or "").split()).lower()

    grouped = {}
    other = []
    for p in others:
        name = " ".join((p.category or "").split())
        if not name:
            other.append(p)
            continue
        g = grouped.setdefault(name.lower(), {"key": name.lower(), "label": name, "packages": []})
        g["packages"].append(p)

    # A to Z, but the current package's category goes first
    sidebar_groups = sorted(
        grouped.values(),
        key=lambda g: (g["key"] != current, g["label"].lower()),
    )
    if other:
        sidebar_groups.append({"key": "other", "label": "Other Packages", "packages": other})

    return render(request, "frontends/package_detail.html", {
        "package": package,
        "sidebar_groups": sidebar_groups,
    })
def _save_booking_enquiry(data):
    """Save to BookingEnquiry using whichever matching fields the model has."""
    fields = {
        f.name: f
        for f in BookingEnquiry._meta.get_fields()
        if getattr(f, "concrete", False) and not f.primary_key
    }
 
    candidates = {
        "name": ["name", "full_name", "customer_name", "fullname"],
        "phone": ["phone", "phone_number", "mobile", "contact_number"],
        "email": ["email", "email_address"],
        "package": ["package", "package_name", "interest", "destination"],
        "start_date": ["start_date", "check_in", "from_date", "travel_date"],
        "end_date": ["end_date", "check_out", "to_date"],
        "guests": ["guests", "guest_count", "persons", "people", "number_of_guests", "adults"],
        "message": ["message", "notes", "comments", "special_requests", "details"],
        "channel": ["channel", "source"],
    }
 
    values = {}
    for key, names in candidates.items():
        raw = data.get(key, "")
        if raw == "":
            continue
        for fname in names:
            f = fields.get(fname)
            if not f or f.is_relation or fname in values:
                continue
            kind = f.get_internal_type()
            if kind in (
                "IntegerField",
                "PositiveIntegerField",
                "SmallIntegerField",
                "PositiveSmallIntegerField",
            ):
                try:
                    values[fname] = int(raw)
                except ValueError:
                    continue
            elif kind == "DateField":
                parsed = parse_date(raw)
                if not parsed:
                    continue
                values[fname] = parsed
            else:
                values[fname] = raw
            break
 
    try:
        BookingEnquiry.objects.create(**values)
        return True
    except Exception:
        return False
 
import re
from django.core.exceptions import ValidationError
from django.core.validators import validate_email
NAME_RE = re.compile(r"[^\W\d_]+(?:[ .'’\-]+[^\W\d_]+)*\.?")   # letters only, no digits
PHONE_RE = re.compile(r"\+?\d{7,15}")


def valid_name(value):
    """Letters, spaces and . ' - only. No digits or symbols."""
    return 2 <= len(value) <= 60 and bool(NAME_RE.fullmatch(value))


def clean_phone(value):
    """Return the phone as digits (optional leading +), or None if invalid."""
    cleaned = re.sub(r"[\s\-()]", "", value)
    return cleaned if PHONE_RE.fullmatch(cleaned) else None


@require_POST
def booking_email(request):
    data = {
        "name": request.POST.get("name", "").strip(),
        "phone": request.POST.get("phone", "").strip(),
        "email": request.POST.get("email", "").strip(),
        "package": request.POST.get("package", "").strip(),
        "start_date": request.POST.get("start_date", "").strip(),
        "end_date": request.POST.get("end_date", "").strip(),
        "guests": request.POST.get("guests", "").strip(),
        "message": request.POST.get("message", "").strip(),
        "channel": request.POST.get("channel", "email").strip() or "email",
    }

    def bad(msg):
        return JsonResponse({"ok": False, "error": msg}, status=400)

    # ---- Name ----
    if not data["name"]:
        return bad("Name is required.")
    if not valid_name(data["name"]):
        return bad("Please enter a valid name (letters only, no numbers).")

    # ---- Phone ----
    if not data["phone"]:
        return bad("Phone number is required.")
    phone = clean_phone(data["phone"])
    if not phone:
        return bad("Please enter a valid phone number (7 to 15 digits).")
    data["phone"] = phone

    # ---- Email (optional, but must be valid if given) ----
    if data["email"]:
        try:
            validate_email(data["email"])
        except ValidationError:
            return bad("Please enter a valid email address.")

    # ---- Dates ----
    if not data["start_date"] or not data["end_date"]:
        return bad("Start date and end date are required.")
    start = parse_date(data["start_date"])
    end = parse_date(data["end_date"])
    if not start or not end:
        return bad("Please enter valid dates.")
    if start < timezone.localdate():
        return bad("Start date cannot be in the past.")
    if end < start:
        return bad("End date cannot be before the start date.")

    # ---- Guests (optional, but must be a sensible number if given) ----
    if data["guests"]:
        if not data["guests"].isdigit() or not (1 <= int(data["guests"]) <= 100):
            return bad("Please enter a valid number of guests.")

    # ---- Keep free-text fields to a sane length ----
    data["package"] = data["package"][:150]
    data["message"] = data["message"][:2000]

    # 1) Always save the enquiry first so the lead is never lost
    saved = _save_booking_enquiry(data)

    # 2) WhatsApp-only submissions just need saving
    if data["channel"] == "whatsapp":
        return JsonResponse({"ok": True, "saved": saved})

    # 3) Email notification
    body = (
        f"New booking enquiry from the website\n\n"
        f"Name: {data['name']}\n"
        f"Phone: {data['phone']}\n"
        f"Email: {data['email'] or '-'}\n"
        f"Package/Interest: {data['package'] or '-'}\n"
        f"Start date: {data['start_date']}\n"
        f"End date: {data['end_date']}\n"
        f"Guests: {data['guests'] or '-'}\n\n"
        f"Message:\n{data['message'] or '-'}\n"
    )

    recipient = getattr(settings, "BOOKING_NOTIFY_EMAIL", settings.DEFAULT_FROM_EMAIL)

    try:
        send_mail(
            subject=f"Booking enquiry - {data['name']}",
            message=body,
            from_email=settings.DEFAULT_FROM_EMAIL,
            recipient_list=[recipient],
            fail_silently=False,
        )
    except Exception:
        if saved:
            # Enquiry is stored, so don't scare the visitor
            return JsonResponse({"ok": True, "saved": True})
        return JsonResponse(
            {"ok": False, "error": "Could not send your enquiry. Please try WhatsApp."},
            status=500,
        )

    return JsonResponse({"ok": True, "saved": saved})
 
 

def booking_packages(request):
    return {"booking_packages": TourPackage.objects.order_by("-created_at")}
def booking_packages(request):
    cats = {}
    for c in TourPackage.objects.exclude(category="").values_list("category", flat=True):
        label = " ".join(c.split())
        cats.setdefault(label.lower(), label)

    locs = {}
    for l in Destination.objects.exclude(location="").values_list("location", flat=True):
        label = " ".join(l.split())
        locs.setdefault(label.lower(), label)

    return {
        "booking_packages": TourPackage.objects.order_by("-created_at"),
        "nav_categories": sorted(
            ({"label": v, "value": slugify(v)} for v in cats.values()),
            key=lambda x: x["label"].lower(),
        ),
        "nav_locations": sorted(
            ({"label": v, "value": slugify(v)} for v in locs.values()),
            key=lambda x: x["label"].lower(),
        ),
    }


import re

from django.shortcuts import render
from django.utils.html import strip_tags
from django.utils.text import slugify

from .models import Destination


# ============================================================
# DESTINATION CATEGORIES  (no extra DB column needed)
# A destination gets a category when its NAME or DESCRIPTION contains
# one of the keywords. Edit the lists any time, no migration needed.
# ============================================================
DESTINATION_CATEGORIES = [
    {
        "key": "beach",
        "label": "Beaches",
        "icon": "fa-umbrella-beach",
        "keywords": [
            "beach", "seashore", "sea shore", "shoreline", "coastline",
            "ബീച്ച്", "കടൽത്തീരം", "കടപ്പുറം",
        ],
    },
    {
        "key": "backwaters",
        "label": "Backwaters",
        "icon": "fa-water",
        "keywords": [
            "backwater", "lagoon", "mangrove", "estuary", "houseboat", "kayak",
            "കായൽ", "കണ്ടൽ",
        ],
    },
    {
        "key": "hills",
        "label": "Hills",
        "icon": "fa-mountain",
        "keywords": [
            "hill", "mountain", "trek", "peak", "valley", "viewpoint",
            "മല", "കുന്ന്",
        ],
    },
    {
        "key": "temples",
        "label": "Temples & Heritage",
        "icon": "fa-vihara",
        "keywords": [
            "temple", "mutt", "ashram", "shrine", "mosque", "church",
            "pilgrim", "heritage", "deity",
            "ക്ഷേത്രം", "പള്ളി", "മസ്ജിദ്",
        ],
    },
    {
        "key": "forts",
        "label": "Forts",
        "icon": "fa-chess-rook",
        "keywords": [
            "fort", "fortress", "citadel", "bastion",
            "കോട്ട",
        ],
    },
    {
        "key": "nature",
        "label": "Nature & Forest",
        "icon": "fa-tree",
        "keywords": [
            "forest", "lake", "river", "waterfall", "wildlife",
            "national park", "forest park", "nature", "garden",
            "വനം", "തടാകം", "പുഴ",
        ],
    },
    {
        "key": "city",
        "label": "City & Leisure",
        "icon": "fa-city",
        "keywords": [
            "marine drive", "promenade", "waterfront", "sunset", "market",
            "shopping", "mall", "museum", "cafe", "café", "city", "walkway",
            "boardwalk", "bridge", "street",
        ],
    },
]

# Destinations that match NO keyword above are never lost: they go here.
FALLBACK_CATEGORY = {"key": "other", "label": "More Places", "icon": "fa-location-dot"}

# A keyword must START at a word boundary: "fort" matches "Fort" / "Forts"
# but not "comfortable". Malayalam keywords match anywhere.
for _c in DESTINATION_CATEGORIES:
    _c["re"] = re.compile(
        r"(?<![A-Za-z])(?:" + "|".join(re.escape(k) for k in _c["keywords"]) + ")",
        re.I,
    )


# A keyword in the NAME is worth this many keyword hits in the description,
# so "Fort Kochi" is a Fort even if its description also mentions heritage or beaches.
NAME_WEIGHT = 10


def _destination_categories(d):
    """
    Return ONE category key for a destination (as a list, so the template stays the same).

    Score per category = NAME_WEIGHT x keyword hits in the name + keyword hits in the description.
    The highest score wins. On a tie, the category listed first in DESTINATION_CATEGORIES wins.
    No keyword found at all -> the fallback category "More Places".
    """
    name = strip_tags(d.name or "")
    desc = strip_tags(d.description or "")

    best_key, best_score = None, 0
    for c in DESTINATION_CATEGORIES:
        score = NAME_WEIGHT * len(c["re"].findall(name)) + len(c["re"].findall(desc))
        if score > best_score:
            best_key, best_score = c["key"], score

    return [best_key or FALLBACK_CATEGORY["key"]]


def destinations(request):
    items = Destination.objects.order_by("-created_at")

    grouped = {}
    other = []
    cat_count = {c["key"]: 0 for c in DESTINATION_CATEGORIES + [FALLBACK_CATEGORY]}

    for d in items:
        # categories for the filter (written into data-cats by the template)
        keys = _destination_categories(d)
        d.f_cats = " ".join(keys)

        # group by location (unchanged)
        name = " ".join((d.location or "").split())
        if not name:
            other.append(d)
            continue
        g = grouped.setdefault(
            name.lower(),
            {"value": slugify(name), "label": name, "destinations": []},
        )
        g["destinations"].append(d)

    groups = sorted(grouped.values(), key=lambda g: g["label"].lower())
    if other:
        groups.append({"value": "other", "label": "Other Destinations", "destinations": other})

    # ?location=kerala -> show only that location
    selected = request.GET.get("location", "").strip()
    if selected:
        groups = [g for g in groups if g["value"] == selected]

    # count categories only for the destinations that are really on the page
    # (so the numbers match what the visitor sees when ?location=... is used)
    for g in groups:
        for d in g["destinations"]:
            for k in d.f_cats.split():
                cat_count[k] += 1

    # All keyword categories are always shown (a chip with 0 is dimmed, so "Beaches"
    # never disappears). The "More Places" fallback only shows when something needs it.
    filter_categories = [
        {"key": c["key"], "label": c["label"], "icon": c["icon"], "count": cat_count[c["key"]]}
        for c in DESTINATION_CATEGORIES
    ]
    if cat_count[FALLBACK_CATEGORY["key"]] > 0:
        filter_categories.append({
            "key": FALLBACK_CATEGORY["key"],
            "label": FALLBACK_CATEGORY["label"],
            "icon": FALLBACK_CATEGORY["icon"],
            "count": cat_count[FALLBACK_CATEGORY["key"]],
        })

    return render(request, "frontends/destinations.html", {
        "groups": groups,
        "selected": selected,
        "filter_categories": filter_categories,
    })
def destination_detail(request, slug):
    destination = get_object_or_404(Destination, slug=slug)
    other_destinations = Destination.objects.exclude(pk=destination.pk).order_by("-created_at")
    return render(request, "frontends/destination_detail.html", {
        "destination": destination,
        "other_destinations": other_destinations,
    })

def gallery(request):
    # Only show categories that actually have images
    categories = (
        Category.objects
        .filter(images__isnull=False)
        .distinct()
        .order_by(Lower("name"))
    )
    images = GalleryImage.objects.select_related("category").order_by("-pk")

    return render(request, "frontends/gallery.html", {
        "categories": categories,
        "images": images,
    })
import json
import urllib.parse
import urllib.request

from django.core.exceptions import ValidationError
from django.core.validators import validate_email


CONTACT_INFO = {
    "address_lines": ["Malabar Routes"],
    "phone": "+91 9446 0626 66",
    "phone_link": "+919446062666",
    "email": "info@malabaroutes.com",
    "map_embed": "https://www.google.com/maps?q=10.166667,77.066667&z=10&output=embed",
    "map_directions": "https://www.google.com/maps/dir/?api=1&destination=10.166667,77.066667",
}


def verify_recaptcha(token, remote_ip=None):
    """Return True if Google confirms the reCAPTCHA token is valid."""
    if not token:
        return False

    payload = {
        "secret": settings.RECAPTCHA_SECRET_KEY,
        "response": token,
    }
    if remote_ip:
        payload["remoteip"] = remote_ip

    try:
        data = urllib.parse.urlencode(payload).encode()
        req = urllib.request.Request(
            "https://www.google.com/recaptcha/api/siteverify",
            data=data,
        )
        with urllib.request.urlopen(req, timeout=5) as resp:
            return json.loads(resp.read().decode()).get("success", False)
    except Exception:
        return False


def contact(request):
    if request.method == "POST":
        is_ajax = request.headers.get("X-Requested-With") == "XMLHttpRequest"

        def fail(msg, status=400):
            if is_ajax:
                return JsonResponse({"ok": False, "error": msg}, status=status)
            messages.error(request, msg)
            return redirect("contact")

        def success():
            if is_ajax:
                return JsonResponse({"ok": True})
            messages.success(request, "Thank you! We have received your message.")
            return redirect("contact")

        # Honeypot: real visitors never fill this hidden field
        if request.POST.get("website"):
            return success()

        # reCAPTCHA check
        token = request.POST.get("g-recaptcha-response", "")
        if not verify_recaptcha(token, request.META.get("REMOTE_ADDR")):
            return fail("Please confirm that you are not a robot.")

        first_name = request.POST.get("first_name", "").strip()
        last_name = request.POST.get("last_name", "").strip()
        phone = request.POST.get("phone", "").strip()
        email = request.POST.get("email", "").strip()
        message = request.POST.get("message", "").strip()

        # ---- Required fields ----
        if not first_name or not last_name or not phone:
            return fail("First name, last name and phone are required.")

        # ---- Names: letters only, no numbers ----
        if not valid_name(first_name):
            return fail("First name should contain letters only, no numbers.")

        if not valid_name(last_name):
            return fail("Last name should contain letters only, no numbers.")

        # ---- Phone: 7 to 15 digits, optional leading + ----
        clean = clean_phone(phone)
        if not clean:
            return fail("Please enter a valid phone number (7 to 15 digits).")
        phone = clean

        # ---- Email (optional, but must be valid if given) ----
        if email:
            try:
                validate_email(email)
            except ValidationError:
                return fail("Please enter a valid email address.")

        # ---- Keep the message to a sane length ----
        message = message[:2000]

        # 1) Save first so the enquiry is never lost
        try:
            ContactMessage.objects.create(
                first_name=first_name,
                last_name=last_name,
                phone=phone,
                email=email or None,
                message=message,
            )
        except Exception:
            return fail("Could not save your message. Please try again.", 500)

        # 2) Email notification (a failure here must not hide the saved enquiry)
        body = (
            "New contact message from the website\n\n"
            f"Name: {first_name} {last_name}\n"
            f"Phone: {phone}\n"
            f"Email: {email or '-'}\n\n"
            f"Message:\n{message or '-'}\n"
        )
        recipient = getattr(
            settings,
            "CONTACT_NOTIFY_EMAIL",
            getattr(settings, "BOOKING_NOTIFY_EMAIL", settings.DEFAULT_FROM_EMAIL),
        )
        try:
            send_mail(
                subject=f"Contact enquiry - {first_name} {last_name}",
                message=body,
                from_email=settings.DEFAULT_FROM_EMAIL,
                recipient_list=[recipient],
                fail_silently=False,
            )
        except Exception:
            pass

        return success()

    return render(request, "frontends/contact.html", {
        "info": CONTACT_INFO,
        "recaptcha_site_key": settings.RECAPTCHA_SITE_KEY,
    })
def terms(request):
    return render(request, "frontends/terms.html", {
        
    })

def custom_404(request, exception=None):
    return render(request, "frontends/404.html", status=404)

def blogs(request):
    qs = Blog.objects.order_by("-created_at")

    query = request.GET.get("q", "").strip()
    if query:
        qs = qs.filter(Q(title__icontains=query) | Q(description__icontains=query))

    return render(request, "frontends/blogs.html", {
        "blogs": qs,
        "query": query,
    })


def blog_detail(request, slug):
    blog = get_object_or_404(Blog, slug=slug)

    recent_blogs = Blog.objects.exclude(pk=blog.pk).order_by("-created_at")[:4]
    older_blog = Blog.objects.filter(created_at__lt=blog.created_at).order_by("-created_at").first()
    newer_blog = Blog.objects.filter(created_at__gt=blog.created_at).order_by("created_at").first()

    return render(request, "frontends/blog_detail.html", {
        "blog": blog,
        "recent_blogs": recent_blogs,
        "older_blog": older_blog,
        "newer_blog": newer_blog,
    })