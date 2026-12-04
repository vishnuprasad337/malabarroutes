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
import html as _html
import re
from email.utils import parseaddr, formataddr
from django.core.mail import EmailMultiAlternatives
from django.templatetags.static import static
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
# ============================================================
# BOOKING ENQUIRY + BOOKING EMAILS (admin notification + customer confirmation)
#
# Replace everything in views.py from `def _save_booking_enquiry` down to the
# end of `def booking_packages` with this file's code.
#
# Images (logo, phone, mail, check) are now EMBEDDED inside the email (CID),
# so they show on localhost and on any domain. EMAIL_ASSET_BASE_URL is no
# longer needed.
#
# Needed static files:
#   static/malabar-static/email/phone.png
#   static/malabar-static/email/mail.png
#   static/malabar-static/email/check.png
#
# Needs in settings.py: DEFAULT_FROM_EMAIL, BOOKING_NOTIFY_EMAIL (optional)
# ============================================================

# ---- imports (add any that are missing at the top of views.py) ----
import hashlib
import html as _html
import logging
import os
import re
from email.mime.image import MIMEImage
from email.utils import formataddr, parseaddr

from django.conf import settings
from django.contrib.staticfiles import finders
from django.core.cache import cache
from django.core.exceptions import ValidationError
from django.core.mail import EmailMultiAlternatives
from django.core.validators import validate_email
from django.http import JsonResponse
from django.utils import timezone
from django.utils.dateparse import parse_date
from django.utils.text import slugify
from django.views.decorators.http import require_POST

from .models import BookingEnquiry, Destination, TourPackage

logger = logging.getLogger(__name__)


# ============================================================
# SAVE ENQUIRY
# ============================================================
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


# ============================================================
# VALIDATION HELPERS
# ============================================================
NAME_RE = re.compile(r"[^\W\d_]+(?:[ .'’\-]+[^\W\d_]+)*\.?")   # letters only, no digits
PHONE_RE = re.compile(r"\+?\d{7,15}")
_SEQUENCES = "01234567890123456789"   # catches 1234567890, 0123456789 ...


def valid_name(value):
    """Letters, spaces and . ' - only. No digits or symbols."""
    return 2 <= len(value) <= 60 and bool(NAME_RE.fullmatch(value))


def clean_phone(value):
    """Return a cleaned phone number, or None if invalid / obviously fake."""
    cleaned = re.sub(r"[\s\-()]", "", value)
    if not PHONE_RE.fullmatch(cleaned):
        return None

    digits = cleaned.lstrip("+")

    # Indian numbers: +91XXXXXXXXXX, 91XXXXXXXXXX or a plain 10-digit number
    is_indian = len(digits) == 10 or (
        digits.startswith("91") and len(digits) == 12
    )
    if is_indian:
        national = digits[-10:]
        if not re.fullmatch(r"[6-9]\d{9}", national):   # real mobiles start with 6-9
            return None
    else:
        national = digits

    # Fake patterns: 9999999999, 9898989898, 1234567890, 9876543210
    if len(set(national)) <= 2:
        return None
    if national in _SEQUENCES or national in _SEQUENCES[::-1]:
        return None

    return cleaned


# ============================================================
# EMAIL BRAND + THEME
# ============================================================
EMAIL_BRAND = {
    "name": "Malabaroutes",
    "phones": [("+91 8848333382", "+918848333382"), ("+91 9526220085", "+919526220085")],
    "email": "malabaroutes@gmail.com",
    "whatsapp": "919526220085",
    "facebook": "https://www.facebook.com/Mmalabaroutes/",
    "instagram": "https://www.instagram.com/malabaroutes/",
    "x": "https://x.com/malabaroutes",
}

# theme colours (same sand + gold as the website)
C_SAND = "#E8D3AC"
C_INK = "#2b2112"
C_GOLD = "#a97a14"
C_GOLD_LIGHT = "#c9972b"
C_PAGE = "#eee5d2"
C_CARD = "#fffaf0"
C_PANEL = "#fbf3e0"
C_LINE = "#eadfc4"
C_MUTED = "#6b5a38"

# Images embedded in the emails (name -> static path)
EMAIL_IMAGE_FILES = {
    "phone": "malabar-static/email/phone.png",
    "mail": "malabar-static/email/mail.png",
    "check": "malabar-static/email/check.png",
}


def _e(value):
    """HTML-escape any user text before it goes into an email."""
    return _html.escape(str(value or ""), quote=True)


def _icon(c, name, size=18):
    """Small text symbol (no image, so it can never show as a broken box)."""
    symbol = {"phone": "&#9742;&#xFE0E;", "mail": "&#9993;&#xFE0E;"}.get(name, "")
    return (
        f'<span style="display:inline-block;vertical-align:middle;margin:0 10px 2px 0;'
        f'font-size:{size}px;line-height:1;color:{C_GOLD};">{symbol}</span>'
    )


# ------------------------------------------------------------
# small HTML building blocks
# ------------------------------------------------------------
def _label(text):
    return (
        f'<div style="font:bold 11px/1 Arial,Helvetica,sans-serif;letter-spacing:1.5px;'
        f'text-transform:uppercase;color:{C_GOLD};">{text}</div>'
    )


def _btn(href, text, bg, color, border=None):
    pad = "13px 24px" if border else "15px 26px"
    bd = f"border:2px solid {border};" if border else ""
    return (
        f'<a class="em-btn" href="{href}" style="display:inline-block;background:{bg};color:{color};'
        f'text-decoration:none;font:bold 15px/1 Arial,Helvetica,sans-serif;padding:{pad};{bd}'
        f'border-radius:50px;margin:0 8px 10px 0;">{text}</a>'
    )


def _trip_block(c):
    """Trip summary box (used by BOTH emails)."""
    lab = "font:16px/1.4 Georgia,serif;color:%s;padding-top:7px;" % C_INK
    return f"""
<table role="presentation" width="100%" cellpadding="0" cellspacing="0" border="0"
       style="background:{C_PANEL};border:1px solid #e3d2a6;border-radius:18px;">
<tr><td style="padding:6px 22px 10px;">
  <table role="presentation" width="100%" cellpadding="0" cellspacing="0" border="0">
    <tr>
      <td colspan="2" style="padding:16px 0 12px;border-bottom:1px solid {C_LINE};">
        {_label("Package / Interest")}
        <div style="font:17px/1.4 Georgia,serif;color:{C_INK};padding-top:7px;">{_e(c["package"]) or "Not specified"}</div>
      </td>
    </tr>
    <tr>
      <td class="em-stack" width="50%" valign="top" style="padding:14px 10px 12px 0;border-bottom:1px solid {C_LINE};">
        {_label("Start date")}<div style="{lab}">{_e(c["start_date"])}</div>
      </td>
      <td class="em-stack" width="50%" valign="top" style="padding:14px 0 12px;border-bottom:1px solid {C_LINE};">
        {_label("End date")}<div style="{lab}">{_e(c["end_date"])}</div>
      </td>
    </tr>
    <tr>
      <td class="em-stack" width="50%" valign="top" style="padding:14px 10px 14px 0;">
        {_label("Duration")}<div style="{lab}">{c["days"]} day{"s" if c["days"] != 1 else ""} / {c["nights"]} night{"s" if c["nights"] != 1 else ""}</div>
      </td>
      <td class="em-stack" width="50%" valign="top" style="padding:14px 0;">
        {_label("Guests")}<div style="{lab}">{_e(c["guests"]) or "Not specified"}</div>
      </td>
    </tr>
  </table>
</td></tr>
</table>"""


def _email_shell(c, preheader, content):
    """The sand + gold frame (header with logo, footer with contacts) around any email."""
    b = EMAIL_BRAND
    phones = " &nbsp;&middot;&nbsp; ".join(
        f'<a href="tel:{link}" style="color:{C_INK};text-decoration:none;font-weight:bold;">{label}</a>'
        for label, link in b["phones"]
    )
    return f"""<!DOCTYPE html>
<html lang="en"><head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>{_e(b["name"])}</title>
<style>
  body {{ margin:0; padding:0; background:{C_PAGE}; -webkit-text-size-adjust:100%; }}
  a {{ color:{C_GOLD}; }}
  @media only screen and (max-width:620px) {{
    .em-card {{ width:100% !important; border-radius:22px !important; }}
    .em-pad {{ padding:26px 20px !important; }}
    .em-stack {{ display:block !important; width:100% !important; padding-right:0 !important; }}
    .em-btn {{ display:block !important; text-align:center !important; margin:0 0 10px 0 !important; }}
  }}
</style></head>
<body style="margin:0;padding:0;background:{C_PAGE};">
<div style="display:none;max-height:0;overflow:hidden;opacity:0;font-size:1px;line-height:1px;color:{C_PAGE};">{_e(preheader)}</div>

<table role="presentation" width="100%" cellpadding="0" cellspacing="0" border="0" bgcolor="{C_PAGE}" style="background:{C_PAGE};">
<tr><td align="center" style="padding:32px 12px;">

<table role="presentation" class="em-card" width="600" cellpadding="0" cellspacing="0" border="0"
       style="width:600px;max-width:600px;background:{C_CARD};border:1px solid #d9c18f;border-radius:28px;overflow:hidden;">

  <!-- HEADER -->
  <tr><td align="center" bgcolor="{C_SAND}" style="background:{C_SAND};padding:30px 24px 22px;border-bottom:1px solid #d9c18f;">
    <table role="presentation" cellpadding="0" cellspacing="0" border="0" align="center">
      <tr>
        <td style="width:26px;border-top:1px solid {C_GOLD};font-size:0;line-height:0;">&nbsp;</td>
        <td style="padding:0 10px;font-family:'Brush Script MT','Segoe Script',Georgia,serif;font-style:italic;font-size:18px;color:{C_GOLD};white-space:nowrap;">Plan your trip with us</td>
        <td style="width:26px;border-top:1px solid {C_GOLD};font-size:0;line-height:0;">&nbsp;</td>
      </tr>
    </table>
  </td></tr>

  <!-- BODY -->
  <tr><td class="em-pad" style="padding:36px 40px 8px;font-family:Georgia,serif;color:{C_INK};">
    {content}
  </td></tr>

  <!-- FOOTER -->
  <tr><td align="center" bgcolor="{C_SAND}" style="background:{C_SAND};padding:26px 24px 28px;border-top:1px solid #d9c18f;font-family:Arial,Helvetica,sans-serif;color:{C_INK};">
    <div style="font-family:Georgia,serif;font-size:18px;font-weight:bold;">{_e(b["name"])}</div>
    <div style="font-size:13px;line-height:1.6;padding-top:6px;">Handcrafted journeys through Kerala and the Malabar coast.</div>
    <div style="font-size:13px;line-height:1.9;padding-top:12px;">{phones}<br>
      <a href="mailto:{b["email"]}" style="color:{C_GOLD};text-decoration:none;">{b["email"]}</a></div>
    <div style="font-size:12px;padding-top:12px;">
      <a href="{b["facebook"]}" style="color:{C_GOLD};text-decoration:none;">Facebook</a> &nbsp;&middot;&nbsp;
      <a href="{b["instagram"]}" style="color:{C_GOLD};text-decoration:none;">Instagram</a> &nbsp;&middot;&nbsp;
      <a href="{b["x"]}" style="color:{C_GOLD};text-decoration:none;">X</a> &nbsp;&middot;&nbsp;
      <a href="https://wa.me/{b["whatsapp"]}" style="color:{C_GOLD};text-decoration:none;">WhatsApp</a>
    </div>
    <div style="font-size:11px;color:{C_MUTED};padding-top:14px;">&copy; {c["year"]} Malabaroutes. All rights reserved.</div>
  </td></tr>

</table>
</td></tr></table>
</body></html>"""


# ------------------------------------------------------------
# ADMIN EMAIL (what you receive)
# ------------------------------------------------------------
def _admin_email_html(c):
    message_html = (
        _e(c["message"]).replace("\n", "<br>")
        if c["message"]
        else f'<span style="color:{C_MUTED};">No message left.</span>'
    )
    email_line = (
        f'<a href="mailto:{_e(c["email"])}" style="color:{C_INK};text-decoration:none;">{_icon(c, "mail")}{_e(c["email"])}</a>'
        if c["email"]
        else f'<span style="color:{C_MUTED};">{_icon(c, "mail")}No email given</span>'
    )
    reply_btn = (
        _btn(f'mailto:{_e(c["email"])}?subject=Your%20Malabaroutes%20enquiry', "Reply by email", "transparent", C_INK, border=C_INK)
        if c["email"]
        else ""
    )
    reply_note = "You can reply to this email to reach the customer directly." if c["email"] else ""

    content = f"""
<table role="presentation" cellpadding="0" cellspacing="0" border="0" style="margin-bottom:14px;"><tr>
  <td style="background:{C_INK};color:{C_SAND};font:bold 11px/1 Arial,Helvetica,sans-serif;letter-spacing:1.5px;text-transform:uppercase;padding:8px 14px;border-radius:50px;">New enquiry</td>
</tr></table>

<h1 style="margin:0 0 6px;font:bold 30px/1.2 Georgia,serif;color:{C_INK};">{_e(c["name"])} wants to plan a trip</h1>
<p style="margin:0 0 26px;font:14px/1.6 Arial,Helvetica,sans-serif;color:{C_MUTED};">Received {_e(c["received_at"])} &middot; via {_e(c["channel"])}</p>

<table role="presentation" width="100%" cellpadding="0" cellspacing="0" border="0" style="background:{C_SAND};border-radius:18px;margin-bottom:18px;">
<tr><td style="padding:20px 22px;">
  {_label("Customer")}
  <div style="font:bold 20px/1.3 Georgia,serif;color:{C_INK};padding-top:8px;">{_e(c["name"])}</div>
  <div style="font:15px/1.9 Arial,Helvetica,sans-serif;color:{C_INK};padding-top:6px;">
    <a href="tel:{_e(c["phone"])}" style="color:{C_INK};text-decoration:none;font-weight:bold;">{_icon(c, "phone")}{_e(c["phone"])}</a><br>
    {email_line}
  </div>
</td></tr></table>

{_trip_block(c)}

<div style="padding:26px 0 8px;">{_label("Message")}</div>
<table role="presentation" width="100%" cellpadding="0" cellspacing="0" border="0"><tr>
  <td style="border-left:3px solid {C_GOLD_LIGHT};background:{C_PANEL};padding:14px 18px;border-radius:0 14px 14px 0;font:16px/1.7 Georgia,serif;color:{C_INK};">{message_html}</td>
</tr></table>

<div style="margin:30px 0 14px;">
  {_btn("tel:" + _e(c["phone"]), "Call now", C_INK, "#ffffff")}
  {_btn("https://wa.me/" + c["phone_digits"], "WhatsApp", C_GOLD_LIGHT, C_INK)}
  {reply_btn}
</div>

<p style="margin:0 0 30px;font:13px/1.6 Arial,Helvetica,sans-serif;color:{C_MUTED};">
  This enquiry is also saved in your admin dashboard under <strong>Booking Enquiries</strong>. {reply_note}
</p>
"""
    return _email_shell(c, f"New enquiry from {c['name']} ({c['phone']})", content)


def _admin_email_text(c):
    return (
        "New booking enquiry from the website\n\n"
        f"Name: {c['name']}\n"
        f"Phone: {c['phone']}\n"
        f"Email: {c['email'] or '-'}\n"
        f"Package/Interest: {c['package'] or '-'}\n"
        f"Start date: {c['start_date']}\n"
        f"End date: {c['end_date']}\n"
        f"Guests: {c['guests'] or '-'}\n"
        f"Received: {c['received_at']} (via {c['channel']})\n\n"
        f"Message:\n{c['message'] or '-'}\n"
    )


# ------------------------------------------------------------
# CUSTOMER EMAIL (what the visitor receives)
# ------------------------------------------------------------
def _customer_email_html(c):
    first = _e(c["name"].split()[0]) if c["name"] else "there"

    def step(n, title, text):
        return f"""
<tr>
  <td width="44" valign="top" style="padding:0 0 18px;">
    <div style="width:32px;height:32px;line-height:32px;text-align:center;background:{C_INK};color:{C_SAND};border-radius:50%;font:bold 14px/32px Arial,Helvetica,sans-serif;">{n}</div>
  </td>
  <td valign="top" style="padding:0 0 18px;">
    <div style="font:bold 17px/1.3 Georgia,serif;color:{C_INK};">{title}</div>
    <div style="font:14px/1.6 Arial,Helvetica,sans-serif;color:{C_MUTED};padding-top:3px;">{text}</div>
  </td>
</tr>"""

    message_block = ""
    if c["message"]:
        message_block = f"""
<div style="padding:24px 0 8px;">{_label("Your message")}</div>
<table role="presentation" width="100%" cellpadding="0" cellspacing="0" border="0"><tr>
  <td style="border-left:3px solid {C_GOLD_LIGHT};background:{C_PANEL};padding:14px 18px;border-radius:0 14px 14px 0;font:16px/1.7 Georgia,serif;color:{C_INK};">{_e(c["message"]).replace(chr(10), "<br>")}</td>
</tr></table>"""

    content = f"""
<table role="presentation" cellpadding="0" cellspacing="0" border="0" align="center" style="margin:0 auto 18px;"><tr>
  <td align="center" width="64" height="64" bgcolor="#2e7d32" style="width:64px;height:64px;border-radius:32px;background:#2e7d32;color:#ffffff;font:bold 34px/64px Arial,Helvetica,sans-serif;text-align:center;">&#10003;</td>
</tr></table>

<h1 style="margin:0 0 10px;text-align:center;font:bold 30px/1.2 Georgia,serif;color:{C_INK};">Thank you, {first}!</h1>
<p style="margin:0 0 28px;text-align:center;font:16px/1.7 Georgia,serif;color:{C_INK};">
  We&rsquo;ve received your enquiry and our team will get back to you shortly to plan your trip.
</p>

<div style="padding:0 0 10px;">{_label("Your trip details")}</div>
{_trip_block(c)}
{message_block}

<div style="padding:32px 0 14px;">{_label("What happens next")}</div>
<table role="presentation" width="100%" cellpadding="0" cellspacing="0" border="0">
  {step(1, "We review your request", "Our travel experts look at your dates, guests and the package you picked.")}
  {step(2, "We contact you", "Expect a call or message on <strong>" + _e(c["phone"]) + "</strong> with a tailored plan and price.")}
  {step(3, "You travel stress-free", "Once you confirm, we take care of everything, from stays to local guides.")}
</table>

<div style="margin:12px 0 14px;text-align:center;">
  {_btn("https://wa.me/" + EMAIL_BRAND["whatsapp"], "Chat on WhatsApp", C_GOLD_LIGHT, C_INK)}
  {_btn("tel:" + EMAIL_BRAND["phones"][0][1], "Call us", C_INK, "#ffffff")}
</div>

<p style="margin:0 0 30px;text-align:center;font:13px/1.6 Arial,Helvetica,sans-serif;color:{C_MUTED};">
  In a hurry? Just reply to this email or message us on WhatsApp.
</p>
"""
    return _email_shell(c, "We've received your enquiry. Our team will contact you shortly.", content)


def _customer_email_text(c):
    return (
        f"Hello {c['name']},\n\n"
        "Thank you for choosing Malabaroutes! We have received your enquiry and our team "
        "will contact you shortly.\n\n"
        "Your trip details\n"
        "-----------------\n"
        f"Package/Interest: {c['package'] or '-'}\n"
        f"Start date: {c['start_date']}\n"
        f"End date: {c['end_date']}\n"
        f"Guests: {c['guests'] or '-'}\n"
        f"Message: {c['message'] or '-'}\n\n"
        f"Questions? Call {EMAIL_BRAND['phones'][0][0]} or WhatsApp "
        f"https://wa.me/{EMAIL_BRAND['whatsapp']}\n\n"
        "Warm regards,\nMalabaroutes\n"
        "Plan your trip with us\n"
    )


# ------------------------------------------------------------
# helpers: context + sending
# ------------------------------------------------------------
def _booking_email_context(request, data, start, end):
    digits = re.sub(r"\D", "", data["phone"])
    if len(digits) == 10:          # local Indian number -> add country code for wa.me
        digits = "91" + digits

    # Only the "Malabaroutes" logo link needs a public URL. If your site is not
    # public yet, set EMAIL_ASSET_BASE_URL in settings.py (optional).
    base = str(getattr(settings, "EMAIL_ASSET_BASE_URL", "") or "").rstrip("/")

    def absolute(path):
        return base + path if base else request.build_absolute_uri(path)

    days = (end - start).days + 1
    return {
        "name": data["name"],
        "phone": data["phone"],
        "phone_digits": digits,
        "email": data["email"],
        "package": data["package"],
        "guests": data["guests"],
        "message": data["message"],
        "channel": data["channel"],
        "start_date": start.strftime("%a, %d %b %Y"),
        "end_date": end.strftime("%a, %d %b %Y"),
        "days": days,
        "nights": max(days - 1, 0),
        "received_at": timezone.localtime().strftime("%d %b %Y, %I:%M %p"),
        "year": timezone.localdate().year,
        "site_url": absolute("/"),
    }


def _static_file_path(rel_path):
    """Find a static file in dev (finders) or in STATIC_ROOT (after collectstatic)."""
    path = finders.find(rel_path)
    if isinstance(path, (list, tuple)):
        path = path[0] if path else None
    if path:
        return path
    root = getattr(settings, "STATIC_ROOT", None)
    if root:
        candidate = os.path.join(str(root), rel_path)
        if os.path.exists(candidate):
            return candidate
    return None


def _send_html_mail(subject, text_body, html_body, to, reply_to=None, images=()):
    _, addr = parseaddr(settings.DEFAULT_FROM_EMAIL)
    from_email = formataddr(("Malabaroutes", addr or settings.DEFAULT_FROM_EMAIL))
    msg = EmailMultiAlternatives(
        subject=subject,
        body=text_body,
        from_email=from_email,
        to=[to],
        reply_to=[reply_to] if reply_to else None,
    )
    msg.attach_alternative(html_body, "text/html")

    # Embed the images inside the email (referenced as cid:malabar_<name>)
    msg.mixed_subtype = "related"
    for name in images:
        path = _static_file_path(EMAIL_IMAGE_FILES[name])
        if not path:
            continue
        with open(path, "rb") as f:
            img = MIMEImage(f.read())
        img.add_header("Content-ID", f"<malabar_{name}>")
        img.add_header("Content-Disposition", "inline", filename=os.path.basename(path))
        msg.attach(img)

    msg.send(fail_silently=False)


# ------------------------------------------------------------
# THE VIEW
# ------------------------------------------------------------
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

    # Honeypot: real visitors never fill this hidden field
    if request.POST.get("website"):
        return JsonResponse({"ok": True, "saved": True})

    # Rate limit: max 5 enquiries per hour per IP
    ip = request.META.get("HTTP_X_FORWARDED_FOR", request.META.get("REMOTE_ADDR", "")).split(",")[0].strip()
    rl_key = f"booking_rl_{ip}"
    try:
        count = cache.get(rl_key, 0)
        if count >= 5:
            return bad("Too many enquiries. Please try again later or contact us on WhatsApp.")
        cache.set(rl_key, count + 1, 3600)
    except Exception:
        logger.exception("Rate limit skipped (cache problem)")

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
        return bad("Please enter a valid phone number (include the country code if outside India).")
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

    # ---- Package (OPTIONAL: delete these 2 lines if a package may be left empty) ----
    if not data["package"]:
        return bad("Please select a package.")

    # ---- Keep free-text fields to a sane length ----
    data["package"] = data["package"][:150]
    data["message"] = data["message"][:2000]

    # ---- Duplicate guard: the same enquiry sent twice within 10 seconds
    #      (double click / double submit) is ignored, so nobody gets 2 emails ----
    fingerprint = "|".join([
        data["phone"], data["email"].lower(), data["package"],
        data["start_date"], data["end_date"], data["guests"], data["message"],
        data["channel"],
    ])
    lock_key = "booking_enquiry_" + hashlib.sha256(fingerprint.encode("utf-8")).hexdigest()
    try:
        if not cache.add(lock_key, 1, 10):
            return JsonResponse({"ok": True, "saved": True, "duplicate": True})
    except Exception:
        logger.exception("Duplicate guard skipped (cache problem)")

    # 1) Always save the enquiry first so the lead is never lost
    saved = _save_booking_enquiry(data)

    # 2) WhatsApp-only submissions just need saving
    if data["channel"] == "whatsapp":
        return JsonResponse({"ok": True, "saved": saved})

    ctx = _booking_email_context(request, data, start, end)

    # 3) Email to the ADMIN (reply-to = the customer, so "Reply" goes to them)
    raw_recipient = (
        getattr(settings, "BOOKING_NOTIFY_EMAIL", "")
        or getattr(settings, "EMAIL_HOST_USER", "")
        or settings.DEFAULT_FROM_EMAIL
    )
    # keep only the plain address ("Name <a@b.com>" -> "a@b.com")
    recipient = parseaddr(str(raw_recipient))[1] or str(raw_recipient)
    logger.warning("Booking enquiry: sending admin email to %s", recipient)
    try:
        _send_html_mail(
            subject=f"New booking enquiry - {data['name']}",
            text_body=_admin_email_text(ctx),
            html_body=_admin_email_html(ctx),
            to=recipient,
            reply_to=data["email"] or None,
        )
    except Exception:
        logger.exception("Admin booking email failed")
        try:
            cache.delete(lock_key)      # let the visitor try again
        except Exception:
            pass
        if not saved:
            return JsonResponse(
                {"ok": False, "error": "Could not send your enquiry. Please try WhatsApp."},
                status=500,
            )
        # enquiry is stored, so don't scare the visitor

    # 4) Confirmation email to the CUSTOMER (only if they gave an email;
    #    a failure here must never break the booking)
    if data["email"]:
        try:
            _send_html_mail(
                subject="We've received your enquiry - Malabaroutes",
                text_body=_customer_email_text(ctx),
                html_body=_customer_email_html(ctx),
                to=data["email"],
                reply_to=EMAIL_BRAND["email"],
            )
        except Exception:
            logger.exception("Customer confirmation email failed")

    return JsonResponse({"ok": True, "saved": saved})
# ------------------------------------------------------------
# context processor
# ------------------------------------------------------------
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


import os
import zipfile
import tempfile
from django.conf import settings
from django.http import FileResponse, HttpResponse
from django.contrib.auth.decorators import user_passes_test

@user_passes_test(lambda u: u.is_superuser)
def download_media_zip(request):
    media_root = str(settings.MEDIA_ROOT)
    if not os.path.isdir(media_root):
        return HttpResponse("MEDIA_ROOT folder not found.", status=404)

    tmp = tempfile.NamedTemporaryFile(suffix=".zip")
    count = 0
    with zipfile.ZipFile(tmp, "w", zipfile.ZIP_STORED) as z:
        for root, _, files in os.walk(media_root):
            for name in files:
                full = os.path.join(root, name)
                z.write(full, os.path.relpath(full, media_root))
                count += 1

    if count == 0:
        tmp.close()
        return HttpResponse("No files in media folder.", status=404)

    tmp.seek(0)
    return FileResponse(tmp, as_attachment=True, filename="media_backup.zip")