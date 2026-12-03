import html
import re

from django.db import models
from django.db.models.signals import post_delete
from django.dispatch import receiver
from django.utils.html import strip_tags
from django.utils.text import slugify


class OptimizedImageModel(models.Model):
    image_fields = []

    class Meta:
        abstract = True

    def save(self, *args, **kwargs):
        from .utils.image_optimizer import convert_to_webp, generate_variants

        converted = []
        for field in self.image_fields:
            f = getattr(self, field, None)
            if f and not getattr(f, "_committed", True):
                try:
                    webp = convert_to_webp(f.file, f.name)
                    f.save(webp.name, webp, save=False)
                    converted.append(field)
                except Exception:
                    pass

        super().save(*args, **kwargs)

        for field in converted:
            try:
                generate_variants(getattr(self, field))
            except Exception:
                pass


@receiver(post_delete)
def remove_image_variants(sender, instance, **kwargs):
    if not isinstance(instance, OptimizedImageModel):
        return
    from .utils.image_optimizer import delete_variants
    for field in instance.image_fields:
        f = getattr(instance, field, None)
        if f and f.name:
            delete_variants(f)


def make_unique_slug(instance, source_text, fallback="item"):
    """
    Build a slug from source_text that fits the model's slug field
    (no 'value too long' errors) and is unique (adds -2, -3 ... if needed).
    """
    model = type(instance)
    max_len = model._meta.get_field("slug").max_length
    base = slugify(source_text)[: max_len - 10].strip("-") or fallback
    slug, n = base, 2
    while model.objects.filter(slug=slug).exclude(pk=instance.pk).exists():
        suffix = f"-{n}"
        slug = base[: max_len - len(suffix)] + suffix
        n += 1
    return slug


class TourPackage(OptimizedImageModel):
    image_fields = ["main_image"]

    PACKAGE_TYPE_CHOICES = [
        ("international", "International"),
        ("domestic", "Domestic (India)"),
        ("hot_selling", "Hot Selling"),
    ]

    name = models.CharField(max_length=200)
    slug = models.SlugField(max_length=255, unique=True, blank=True)
    description = models.TextField()
    main_image = models.ImageField(upload_to="packages/")
    duration = models.CharField(max_length=100, blank=True, help_text="e.g. 7 Days / 6 Nights")
    price_from = models.DecimalField(max_digits=10, decimal_places=2, null=True, blank=True)
    package_type = models.CharField(
        max_length=20,
        choices=PACKAGE_TYPE_CHOICES,
        default="domestic",
        help_text="Category of the tour package",
    )

    # Free-text category used to group packages on the packages page
    category = models.CharField(
        max_length=100,
        blank=True,
        help_text="e.g. South Kerala. Packages with the same category are grouped together.",
    )

    highlights = models.TextField(blank=True, help_text="Key highlights, one per line")
    inclusions = models.TextField(blank=True, help_text="What is included, one per line")
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]
        verbose_name_plural = "Tour Packages"

    def __str__(self):
        return self.name

    @property
    def highlights_list(self):
        return [h.strip() for h in self.highlights.splitlines() if h.strip()]

    @property
    def inclusions_list(self):
        return [i.strip() for i in self.inclusions.splitlines() if i.strip()]

    @property
    def card_description(self):
        text = self.description or ""
        text = re.sub(r"<br\s*/?>|</p>|</li>", " ", text)
        return strip_tags(text).strip()

    @property
    def inclusions_short(self):
        """First 4 inclusions as plain text, for the package card."""
        text = self.inclusions or ""
        text = re.sub(r"<br\s*/?>|</p>|</li>", "\n", text)
        text = html.unescape(strip_tags(text))
        return [line.strip() for line in text.splitlines() if line.strip()][:4]

    def save(self, *args, **kwargs):
        if not self.slug:
            self.slug = make_unique_slug(self, self.name, "package")
        super().save(*args, **kwargs)


class Destination(OptimizedImageModel):
    image_fields = ["image"]

    # Destination Type Choices
    DOMESTIC = "domestic"
    INTERNATIONAL = "international"

    DESTINATION_TYPE_CHOICES = [
        (DOMESTIC, "Domestic"),
        (INTERNATIONAL, "International"),
    ]

    name = models.CharField(max_length=200)
    slug = models.SlugField(max_length=255, unique=True, blank=True)
    description = models.TextField()
    image = models.ImageField(upload_to="destinations/")
    location = models.CharField(
        max_length=200,
        blank=True,
        help_text="Country or region",
    )

    destination_type = models.CharField(
        max_length=20,
        choices=DESTINATION_TYPE_CHOICES,
        default=DOMESTIC,
        help_text="Select destination type",
    )

    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]
        verbose_name_plural = "Destinations"

    def __str__(self):
        return self.name

    def save(self, *args, **kwargs):
        if not self.slug:
            self.slug = make_unique_slug(self, self.name, "destination")
        super().save(*args, **kwargs)


class DestinationImage(OptimizedImageModel):
    image_fields = ["image"]

    destination = models.ForeignKey(
        Destination,
        on_delete=models.CASCADE,
        related_name="images",
    )
    image = models.ImageField(upload_to="destinations/extra/")
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["created_at"]
        verbose_name_plural = "Destination Images"

    def __str__(self):
        return f"{self.destination.name} - image {self.pk}"


class Category(models.Model):
    name = models.CharField(max_length=100, unique=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name_plural = "Categories"

    def __str__(self):
        return self.name


class GalleryImage(OptimizedImageModel):
    image_fields = ["image"]

    category = models.ForeignKey(Category, on_delete=models.CASCADE, related_name="images")
    title = models.CharField(max_length=150, blank=True, null=True)
    image = models.ImageField(upload_to="gallery/")
    uploaded_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return self.title if self.title else f"Image {self.id}"


class Blog(OptimizedImageModel):
    image_fields = ["image"]

    image = models.ImageField(upload_to="blogs/")
    slug = models.SlugField(max_length=255, unique=True, blank=True)
    title = models.CharField(max_length=200)
    description = models.TextField()
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return self.title

    @property
    def excerpt(self):
        text = re.sub(r"<br\s*/?>|</p>|</li>", " ", self.description or "")
        return html.unescape(strip_tags(text)).strip()

    def save(self, *args, **kwargs):
        if not self.slug:
            self.slug = make_unique_slug(self, self.title, "blog")
        super().save(*args, **kwargs)


class Testimonial(OptimizedImageModel):
    image_fields = ["image"]

    name = models.CharField(max_length=100)
    image = models.ImageField(upload_to="testimonials/", blank=True, null=True)
    review = models.TextField()
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return self.name


class ContactMessage(models.Model):
    first_name = models.CharField(max_length=100)
    last_name = models.CharField(max_length=100)
    phone = models.CharField(max_length=20)
    email = models.EmailField(blank=True, null=True)
    message = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.first_name} {self.last_name} - {self.phone}"


class BookingEnquiry(models.Model):
    name = models.CharField(max_length=150)
    phone = models.CharField(max_length=20)
    package = models.CharField(max_length=200, blank=True, null=True)
    start_date = models.DateField()
    end_date = models.DateField()
    adults = models.PositiveIntegerField()
    children = models.PositiveIntegerField(default=0)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name_plural = "Booking Enquiries"
        ordering = ["-created_at"]

    def __str__(self):
        return f"{self.name} - {self.package} ({self.created_at.date()})"


class Activity(OptimizedImageModel):
    """Experiences / activities shown on the website (managed from admin)."""

    image_fields = ["image"]

    title = models.CharField(max_length=200)
    slug = models.SlugField(max_length=220, unique=True, blank=True)
    image = models.ImageField(upload_to="activities/", blank=True, null=True)
    description = models.TextField(
        help_text="Rich text (bullets, bold, etc.)"
    )
    order = models.PositiveIntegerField(
        default=0, help_text="Lower numbers appear first"
    )
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["order", "-created_at"]
        verbose_name = "Activity"
        verbose_name_plural = "Activities"

    def __str__(self):
        return self.title

    def save(self, *args, **kwargs):
        if not self.slug:
            slug = make_unique_slug(self, self.title, "activity")
            if slug == "create":  # reserved: clashes with the create URL
                slug = make_unique_slug(self, "create-activity", "activity")
            self.slug = slug
        super().save(*args, **kwargs)