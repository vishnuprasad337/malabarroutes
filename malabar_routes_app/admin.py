import json
import os

from django import forms
from django.contrib import admin, messages
from django.contrib.admin.widgets import AdminFileWidget
from django.core.exceptions import PermissionDenied
from django.db import models, transaction
from django.forms import modelformset_factory
from django.http import HttpResponse
from django.shortcuts import redirect
from django.template import RequestContext, Template
from django.urls import path, reverse
from django.utils.html import escape, format_html
from django.utils.safestring import mark_safe

from .models import (
    Activity,
    Blog,
    BookingEnquiry,
    Category,
    ContactMessage,
    Destination,
    DestinationImage,
    GalleryImage,
    TourPackage,
    Testimonial,
)


# ---------------------------------------------------------------
# Widgets: rich text editor + paste/preview for images
# ---------------------------------------------------------------
class RichTextWidget(forms.Textarea):
    """CKEditor 5 on a textarea (same editor as your dashboard pages)."""

    class Media:
        js = ("https://cdn.ckeditor.com/ckeditor5/41.4.2/classic/ckeditor.js",)

    def use_required_attribute(self, initial):
        # A hidden, required textarea blocks form submit in the browser.
        # Django still validates "required" on the server.
        return False

    def render(self, name, value, attrs=None, renderer=None):
        html = super().render(name, value, attrs, renderer)
        field_id = self.build_attrs(self.attrs, attrs).get("id") or f"id_{name}"
        script = """
<style>.ck-editor__editable_inline{min-height:220px;}.ck-editor{max-width:900px;}</style>
<script>
(function () {
    var id = %s;
    if (id.indexOf('__prefix__') !== -1) return;
    function init() {
        var el = document.getElementById(id);
        if (!el || !window.ClassicEditor) return;
        ClassicEditor.create(el, {
            toolbar: ['heading', '|', 'bold', 'italic', 'link', 'bulletedList', 'numberedList', '|', 'undo', 'redo']
        }).catch(function (e) { console.error(e); });
    }
    if (document.readyState === 'loading') {
        document.addEventListener('DOMContentLoaded', init);
    } else {
        init();
    }
})();
</script>
""" % json.dumps(field_id)
        return mark_safe(html + script)


class PasteImageWidget(AdminFileWidget):
    """Admin file input + paste box + drag and drop + live preview."""

    def render(self, name, value, attrs=None, renderer=None):
        html = super().render(name, value, attrs, renderer)
        field_id = self.build_attrs(self.attrs, attrs).get("id") or f"id_{name}"
        extra = """
<div class="pi-wrap" style="margin-top:10px;">
    <div id="%(id)s_zone" class="pi-zone" tabindex="0" role="button">
        <strong>Paste image here</strong>
        <span>Click this box, then press Ctrl+V (Cmd+V on Mac) &middot; or drag an image onto it</span>
    </div>
    <div id="%(id)s_status" class="pi-status"></div>
    <div id="%(id)s_preview" class="pi-preview" style="display:none;"></div>
</div>
<style>
.pi-zone{display:flex;flex-direction:column;gap:2px;padding:14px 16px;border:2px dashed #b8c4d0;border-radius:8px;background:#f7f9fb;cursor:pointer;max-width:520px;outline:none;color:#333;}
.pi-zone span{font-size:12px;color:#777;}
.pi-zone:hover{border-color:#79aec8;background:#f0f7fb;}
.pi-zone:focus,.pi-zone.pi-active{border-color:#417690;background:#e8f3f9;box-shadow:0 0 0 3px rgba(65,118,144,.18);}
.pi-status{font-size:12px;margin-top:6px;min-height:16px;color:#666;}
.pi-status.ok{color:#2e7d32;}
.pi-status.err{color:#c62828;}
.pi-preview img{max-width:260px;max-height:200px;border-radius:6px;border:1px solid #ddd;margin-top:8px;}
</style>
<script>
(function () {
    var id = %(id_json)s;
    if (id.indexOf('__prefix__') !== -1) return;
    var input = document.getElementById(id);
    var zone = document.getElementById(id + '_zone');
    var statusEl = document.getElementById(id + '_status');
    var preview = document.getElementById(id + '_preview');
    if (!input || !zone) return;
    var MAX = 2 * 1024 * 1024;

    function setStatus(msg, cls) { statusEl.textContent = msg; statusEl.className = 'pi-status ' + (cls || ''); }

    function showPreview(file) {
        var r = new FileReader();
        r.onload = function (e) {
            preview.innerHTML = '<img src="' + e.target.result + '" alt="Preview">';
            preview.style.display = 'block';
        };
        r.readAsDataURL(file);
    }

    function useFile(file, label) {
        var ext = (file.type.split('/')[1] || 'png').replace('jpeg', 'jpg').replace('+xml', '');
        var named = new File([file], 'pasted-image-' + Date.now() + '.' + ext, {type: file.type});
        var dt = new DataTransfer();
        dt.items.add(named);
        input.files = dt.files;
        showPreview(named);
        var kb = Math.round(named.size / 1024);
        if (named.size > MAX) {
            setStatus(label + ' (' + kb + ' KB) is over 2MB. Consider a smaller image.', 'err');
        } else {
            setStatus(label + ' (' + kb + ' KB).', 'ok');
        }
        zone.classList.add('pi-active');
        setTimeout(function () { zone.classList.remove('pi-active'); }, 800);
    }

    input.addEventListener('change', function () {
        if (input.files && input.files[0] && input.files[0].name.indexOf('pasted-image-') !== 0) {
            showPreview(input.files[0]);
            setStatus('', '');
        }
    });

    zone.addEventListener('click', function () {
        zone.focus();
        setStatus('Ready. Press Ctrl+V (Cmd+V on Mac) to paste your image.', '');
    });

    zone.addEventListener('paste', function (e) {
        var items = (e.clipboardData && e.clipboardData.items) || [];
        for (var i = 0; i < items.length; i++) {
            if (items[i].kind === 'file' && items[i].type.indexOf('image/') === 0) {
                var f = items[i].getAsFile();
                if (f) { e.preventDefault(); useFile(f, 'Image pasted'); return; }
            }
        }
        setStatus('No image found in the clipboard. Copy an image first, then paste.', 'err');
    });

    zone.addEventListener('dragover', function (e) { e.preventDefault(); zone.classList.add('pi-active'); });
    zone.addEventListener('dragleave', function () { zone.classList.remove('pi-active'); });
    zone.addEventListener('drop', function (e) {
        e.preventDefault();
        zone.classList.remove('pi-active');
        var files = e.dataTransfer && e.dataTransfer.files;
        if (files && files[0] && files[0].type.indexOf('image/') === 0) {
            useFile(files[0], 'Image added');
        } else {
            setStatus('That file is not an image.', 'err');
        }
    });
})();
</script>
""" % {"id": field_id, "id_json": json.dumps(field_id)}
        return mark_safe(html + extra)


# ---------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------
def thumb(image_field, size=60):
    """Small image preview used in list pages and edit pages."""
    if image_field and getattr(image_field, "name", None):
        try:
            return format_html(
                '<img src="{}" style="width:{}px;height:{}px;object-fit:cover;'
                'border-radius:6px;border:1px solid #ddd;" />',
                image_field.url, size, size,
            )
        except Exception:
            pass
    return "-"


def plain_to_html(text):
    """Plain text typed in the bulk form becomes <p> paragraphs.
    Text that already contains HTML is left as it is."""
    text = (text or "").strip()
    if not text or "<" in text:
        return text
    lines = [line.strip() for line in text.splitlines() if line.strip()]
    return "".join(f"<p>{escape(line)}</p>" for line in lines)


def plain_to_bullets(text):
    """Plain text, one item per line, becomes a bullet list.
    Text that already contains HTML is left as it is."""
    text = (text or "").strip()
    if not text or "<" in text:
        return text
    lines = [line.strip() for line in text.splitlines() if line.strip()]
    return "<ul>" + "".join(f"<li>{escape(line)}</li>" for line in lines) + "</ul>"


class ImagePreviewMixin:
    """
    - adds 'preview' / 'preview_large' columns (set `preview_field`)
    - image fields get the paste/drag/preview widget
    - fields named in `rich_text_fields` get the rich text editor
    """
    preview_field = "image"
    rich_text_fields = ()

    def formfield_for_dbfield(self, db_field, request, **kwargs):
        if isinstance(db_field, models.ImageField):
            kwargs["widget"] = PasteImageWidget
        elif isinstance(db_field, models.TextField) and db_field.name in self.rich_text_fields:
            kwargs["widget"] = RichTextWidget
        return super().formfield_for_dbfield(db_field, request, **kwargs)

    @admin.display(description="Preview")
    def preview(self, obj):
        return thumb(getattr(obj, self.preview_field, None))

    @admin.display(description="Current image")
    def preview_large(self, obj):
        return thumb(getattr(obj, self.preview_field, None), size=200)


# ---------------------------------------------------------------
# Bulk add (shared by every model that needs it)
# ---------------------------------------------------------------
class BulkBaseForm(forms.ModelForm):
    """
    Base for the forms on the bulk-add page (one form per item).
      html_fields    plain text -> <p> paragraphs
      bullet_fields  plain text, one per line -> bullet list
    """
    html_fields = ("description",)
    bullet_fields = ()

    def clean(self):
        cleaned = super().clean()
        for name in self.html_fields:
            if name in cleaned:
                cleaned[name] = plain_to_html(cleaned[name])
        for name in self.bullet_fields:
            if name in cleaned:
                cleaned[name] = plain_to_bullets(cleaned[name])
        return cleaned


# The bulk-add page lives here as a string, so no template file is needed.
# Flow: one full form at a time. "Next" opens another form, "Save all" saves everything.
BULK_ADD_TEMPLATE = r"""
{% extends "admin/base_site.html" %}

{% block breadcrumbs %}
<div class="breadcrumbs">
    <a href="{% url 'admin:index' %}">Home</a> &rsaquo;
    <a href="{{ changelist_url }}">{{ opts.verbose_name_plural|capfirst }}</a> &rsaquo;
    Bulk add
</div>
{% endblock %}

{% block extrastyle %}
{{ block.super }}
<style>
    .bulk-box { background: var(--body-bg, #fff); border: 1px solid var(--hairline-color, #ddd); border-radius: 8px; padding: 18px; margin-bottom: 28px; max-width: 780px; }
    .bulk-box h2 { margin-top: 0; }
    .hint { color: var(--body-quiet-color, #666); font-size: 13px; margin: 4px 0 12px; }
    .step-label { font-weight: 600; font-size: 15px; margin-bottom: 10px; color: #417690; }
    .step-card { border: 1px solid var(--hairline-color, #ddd); border-radius: 8px; padding: 16px; background: var(--darkened-bg, #f9fafb); }
    .f-row { margin-bottom: 14px; }
    .f-row label { display: block; font-weight: 600; font-size: 13px; margin-bottom: 4px; }
    .f-row input[type=text], .f-row input[type=number], .f-row select, .f-row textarea { width: 100%; box-sizing: border-box; }
    .f-row textarea { min-height: 110px; }
    .f-row .errorlist { margin: 0 0 4px; padding: 0; }
    .f-preview img { max-width: 200px; max-height: 150px; margin-top: 8px; border-radius: 6px; border: 1px solid #ddd; display: block; }
    .bulk-actions { margin-top: 16px; display: flex; gap: 10px; align-items: center; flex-wrap: wrap; }
    .btn-step { background: #eef0ff; border: 1px solid #c7cbff; color: #3730a3; padding: 9px 16px; border-radius: 6px; cursor: pointer; font-size: 14px; }
    .btn-step:disabled { opacity: .4; cursor: default; }
    .quick-row { display: flex; gap: 14px; align-items: center; flex-wrap: wrap; }
    .pi-zone { display: flex; flex-direction: column; gap: 2px; padding: 14px 16px; border: 2px dashed #b8c4d0; border-radius: 8px; background: #f7f9fb; cursor: pointer; max-width: 520px; outline: none; color: #333; margin-top: 10px; }
    .pi-zone span { font-size: 12px; color: #777; }
    .pi-zone:hover { border-color: #79aec8; background: #f0f7fb; }
    .pi-zone:focus, .pi-zone.pi-active { border-color: #417690; background: #e8f3f9; box-shadow: 0 0 0 3px rgba(65,118,144,.18); }
    .pi-status { font-size: 12px; margin-top: 6px; min-height: 16px; color: #666; }
    .pi-status.ok { color: #2e7d32; }
    .pi-status.err { color: #c62828; }
</style>
{% endblock %}

{% block content %}
<div id="content-main">

    <div class="bulk-box">
        <h2>Add several {{ opts.verbose_name_plural }}</h2>
        <p class="hint">Fill in the details, then click <strong>Next {{ opts.verbose_name }} &rarr;</strong> to open another form. When you have added them all, click <strong>Save all</strong> once. Blank forms are ignored. Plain text in text areas becomes paragraphs (or bullets for highlights and inclusions).</p>

        <form method="post" enctype="multipart/form-data" id="bulk-form" novalidate>
            {% csrf_token %}
            <input type="hidden" name="mode" value="rows">
            {{ formset.management_form }}

            {% if formset.non_form_errors %}
                <div class="errornote">{{ formset.non_form_errors }}</div>
            {% endif %}

            <div class="step-label" id="step-label"></div>

            <div id="cards">
                {% for form in formset %}
                <div class="step-card">
                    {% for h in form.hidden_fields %}{{ h }}{% endfor %}
                    {% if form.non_field_errors %}<div class="errornote">{{ form.non_field_errors }}</div>{% endif %}
                    {% for field in form.visible_fields %}
                    <div class="f-row">
                        <label>{{ field.label }}{% if field.field.required %} *{% endif %}</label>
                        {{ field.errors }}
                        {{ field }}
                    </div>
                    {% endfor %}
                </div>
                {% endfor %}
            </div>

            <div class="bulk-actions">
                <button type="button" class="btn-step" id="prev-btn">&larr; Previous</button>
                <button type="button" class="btn-step" id="next-btn">Next {{ opts.verbose_name }} &rarr;</button>
                <input type="submit" value="Save all" class="default">
                <input type="submit" name="_addanother" value="Save all and add more">
                <a href="{{ changelist_url }}">Cancel</a>
            </div>
        </form>

        <template id="empty-card">
            <div class="step-card">
                {% for h in formset.empty_form.hidden_fields %}{{ h }}{% endfor %}
                {% for field in formset.empty_form.visible_fields %}
                <div class="f-row">
                    <label>{{ field.label }}{% if field.field.required %} *{% endif %}</label>
                    {{ field }}
                </div>
                {% endfor %}
            </div>
        </template>
    </div>

    <div class="bulk-box">
        <h2>Quick add from images</h2>
        <p class="hint">Select many images at once. One item is created per image, named after the file (for example <em>river-rafting.jpg</em> becomes "River Rafting"). Add the details afterwards by editing each one.</p>

        <form method="post" enctype="multipart/form-data">
            {% csrf_token %}
            <input type="hidden" name="mode" value="images">
            <div class="quick-row">
                <input type="file" name="images" accept="image/*" multiple required>
                {% if quick_field %}
                <label>
                    {{ quick_label }}:
                    <select name="{{ quick_field }}">
                        {% for value, label in quick_choices %}
                            <option value="{{ value }}">{{ label }}</option>
                        {% endfor %}
                    </select>
                </label>
                {% endif %}
                <input type="submit" value="Create from images" class="default">
            </div>
        </form>
    </div>
</div>

<script>
    (function () {
        var NOUN = "{{ opts.verbose_name|escapejs }}";
        var total = document.getElementById('id_form-TOTAL_FORMS');
        var cardsBox = document.getElementById('cards');
        var tpl = document.getElementById('empty-card');
        var label = document.getElementById('step-label');
        var prevBtn = document.getElementById('prev-btn');
        var nextBtn = document.getElementById('next-btn');
        var form = document.getElementById('bulk-form');
        var current = 0;

        function cards() { return cardsBox.querySelectorAll('.step-card'); }

        function show(i) {
            var list = cards();
            if (i < 0) i = 0;
            if (i > list.length - 1) i = list.length - 1;
            current = i;
            for (var k = 0; k < list.length; k++) {
                list[k].style.display = (k === i) ? 'block' : 'none';
            }
            label.textContent = NOUN.charAt(0).toUpperCase() + NOUN.slice(1) + ' ' + (i + 1) + ' of ' + list.length;
            prevBtn.disabled = (i === 0);
        }

        function addCard() {
            var index = parseInt(total.value, 10);
            cardsBox.insertAdjacentHTML('beforeend', tpl.innerHTML.replace(/__prefix__/g, index));
            total.value = index + 1;
            var all = cards();
            enhance(all[all.length - 1]);
        }

        nextBtn.addEventListener('click', function () {
            if (current >= cards().length - 1) addCard();
            show(current + 1);
            window.scrollTo({top: 0, behavior: 'smooth'});
        });

        prevBtn.addEventListener('click', function () {
            show(current - 1);
            window.scrollTo({top: 0, behavior: 'smooth'});
        });

        // Enter in a text box goes to the next form instead of saving by accident
        form.addEventListener('keydown', function (e) {
            if (e.key !== 'Enter') return;
            var t = e.target;
            if (t.tagName === 'TEXTAREA' || t.type === 'submit' || t.type === 'button') return;
            e.preventDefault();
            nextBtn.click();
        });

        // ---- Image paste / drag and drop / preview, per card ----
        function showPreview(card, file) {
            var box = card.querySelector('.f-preview');
            if (!box) return;
            box.innerHTML = '';
            var img = document.createElement('img');
            img.src = URL.createObjectURL(file);
            box.appendChild(img);
        }

        function setStatus(card, msg, cls) {
            var st = card.querySelector('.pi-status');
            if (st) { st.textContent = msg; st.className = 'pi-status ' + (cls || ''); }
        }

        function setFile(card, file, label) {
            var input = card.querySelector('input[type=file]');
            if (!input) return;
            var ext = (file.type.split('/')[1] || 'png').replace('jpeg', 'jpg').replace('+xml', '');
            var named = new File([file], 'pasted-image-' + Date.now() + '.' + ext, {type: file.type});
            var dt = new DataTransfer();
            dt.items.add(named);
            input.files = dt.files;
            showPreview(card, named);
            var kb = Math.round(named.size / 1024);
            if (named.size > 2 * 1024 * 1024) {
                setStatus(card, label + ' (' + kb + ' KB) is over 2MB. Consider a smaller image.', 'err');
            } else {
                setStatus(card, label + ' (' + kb + ' KB).', 'ok');
            }
            var zone = card.querySelector('.pi-zone');
            zone.classList.add('pi-active');
            setTimeout(function () { zone.classList.remove('pi-active'); }, 800);
        }

        function enhance(card) {
            var input = card.querySelector('input[type=file]');
            if (!input || card.querySelector('.pi-zone')) return;
            var wrap = document.createElement('div');
            wrap.innerHTML =
                '<div class="pi-zone" tabindex="0" role="button">' +
                '<strong>Paste image here</strong>' +
                '<span>Press Ctrl+V (Cmd+V on Mac) anywhere on this page &middot; or drag an image onto this box</span>' +
                '</div><div class="pi-status"></div><div class="f-preview"></div>';
            input.parentNode.appendChild(wrap);
            var zone = wrap.querySelector('.pi-zone');

            zone.addEventListener('click', function () {
                zone.focus();
                setStatus(card, 'Ready. Press Ctrl+V (Cmd+V on Mac) to paste your image.', '');
            });
            zone.addEventListener('dragover', function (e) { e.preventDefault(); zone.classList.add('pi-active'); });
            zone.addEventListener('dragleave', function () { zone.classList.remove('pi-active'); });
            zone.addEventListener('drop', function (e) {
                e.preventDefault();
                zone.classList.remove('pi-active');
                var files = e.dataTransfer && e.dataTransfer.files;
                if (files && files[0] && files[0].type.indexOf('image/') === 0) {
                    setFile(card, files[0], 'Image added');
                } else {
                    setStatus(card, 'That file is not an image.', 'err');
                }
            });
        }

        // Paste goes into the form you are looking at (unless you are typing in a text box)
        document.addEventListener('paste', function (e) {
            var t = e.target;
            if (t && (t.tagName === 'TEXTAREA' || (t.tagName === 'INPUT' && t.type !== 'file'))) return;
            var items = (e.clipboardData && e.clipboardData.items) || [];
            for (var i = 0; i < items.length; i++) {
                if (items[i].kind === 'file' && items[i].type.indexOf('image/') === 0) {
                    var f = items[i].getAsFile();
                    var card = cards()[current];
                    if (f && card) { e.preventDefault(); setFile(card, f, 'Image pasted'); return; }
                }
            }
        });

        // Normal "Choose File" also shows a preview
        cardsBox.addEventListener('change', function (e) {
            var t = e.target;
            if (!t || t.type !== 'file' || !t.files || !t.files[0]) return;
            var card = t.closest('.step-card');
            showPreview(card, t.files[0]);
            setStatus(card, '', '');
        });

        // Start on the first card that has errors (after a failed save), otherwise the first card
        var existing = cards();
        for (var j = 0; j < existing.length; j++) enhance(existing[j]);

        var start = 0;
        var list = cards();
        for (var k = 0; k < list.length; k++) {
            if (list[k].querySelector('.errorlist, .errornote')) { start = k; break; }
        }
        show(start);
    })();
</script>
{% endblock %}
"""


class BulkAddMixin:
    """
    Adds a 'Bulk add' page to a ModelAdmin: one form at a time, a Next button
    to open another form, and a single Save all. Also a quick-add from many
    images. Set on the admin class:

        bulk_form          form class for one item (subclass BulkBaseForm)
        bulk_title_field   field filled from the image file name (or None)
        bulk_image_field   name of the image field
        bulk_text_field    required text field that gets "" in quick add (or None)
        bulk_quick_choice  optional (field_name, label, choices) for quick add
        bulk_extra_rows    how many forms to open at the start (default 1)
    """
    bulk_form = None
    bulk_title_field = "title"
    bulk_image_field = "image"
    bulk_text_field = "description"
    bulk_quick_choice = None
    bulk_extra_rows = 1

    @property
    def bulk_url_name(self):
        return f"bulk_add_{self.model._meta.model_name}"

    def get_bulk_quick_choice(self, request):
        """Override to build choices from the database."""
        return self.bulk_quick_choice

    def get_urls(self):
        custom = [
            path(
                "bulk-add/",
                self.admin_site.admin_view(self.bulk_add_view),
                name=self.bulk_url_name,
            ),
        ]
        return custom + super().get_urls()

    def add_view(self, request, form_url="", extra_context=None):
        # The normal "+ Add" button opens the step-by-step page instead.
        # Popups (the green + next to a dropdown) keep the normal single form.
        if (
            request.method == "GET"
            and "_popup" not in request.GET
            and self.has_add_permission(request)
        ):
            return redirect(reverse(f"admin:{self.bulk_url_name}"))
        return super().add_view(request, form_url, extra_context)

    def bulk_add_view(self, request):
        if not self.has_add_permission(request):
            raise PermissionDenied

        opts = self.model._meta
        changelist_url = reverse(f"admin:{opts.app_label}_{opts.model_name}_changelist")
        bulk_url = reverse(f"admin:{self.bulk_url_name}")
        FormSet = modelformset_factory(
            self.model,
            form=self.bulk_form,
            extra=self.bulk_extra_rows,
            can_delete=False,
        )
        queryset = self.model.objects.none()
        formset = FormSet(queryset=queryset)
        quick = self.get_bulk_quick_choice(request)

        if request.method == "POST":
            mode = request.POST.get("mode")

            # --- Mode 1: step-by-step forms (one Save click, all or nothing) ---
            if mode == "rows":
                formset = FormSet(request.POST, request.FILES, queryset=queryset)
                if formset.is_valid():
                    with transaction.atomic():
                        created = formset.save()
                    if created:
                        self.message_user(
                            request,
                            f"{len(created)} {opts.verbose_name_plural} saved.",
                            messages.SUCCESS,
                        )
                        if "_addanother" in request.POST:
                            return redirect(bulk_url)
                        return redirect(changelist_url)
                    self.message_user(request, "Nothing to save. Fill in at least one form.", messages.WARNING)
                else:
                    self.message_user(
                        request,
                        "Nothing was saved. Fix the errors below, re-select any images, and click Save all again.",
                        messages.ERROR,
                    )

            # --- Mode 2: quick add from many images ---
            elif mode == "images":
                files = request.FILES.getlist("images")
                extra = {}
                problem = None

                if quick:
                    field_name, _label, choices = quick
                    if not choices:
                        problem = f"Add at least one {_label.lower()} first."
                    else:
                        valid = {str(value) for value, _ in choices}
                        chosen = request.POST.get(field_name)
                        if chosen not in valid:
                            chosen = str(choices[0][0])
                        attname = self.model._meta.get_field(field_name).attname
                        extra[attname] = chosen

                if problem:
                    self.message_user(request, problem, messages.WARNING)
                elif not files:
                    self.message_user(request, "Please choose at least one image.", messages.WARNING)
                else:
                    with transaction.atomic():
                        for f in files:
                            data = {self.bulk_image_field: f, **extra}
                            if self.bulk_title_field:
                                base = os.path.splitext(f.name)[0]
                                title = base.replace("-", " ").replace("_", " ").strip().title() or "Untitled"
                                max_len = self.model._meta.get_field(self.bulk_title_field).max_length
                                if max_len:
                                    title = title[:max_len].strip() or "Untitled"
                                data[self.bulk_title_field] = title
                            if self.bulk_text_field:
                                data[self.bulk_text_field] = ""
                            self.model(**data).save()
                    self.message_user(
                        request,
                        f"{len(files)} {opts.verbose_name_plural} created from images.",
                        messages.SUCCESS,
                    )
                    return redirect(changelist_url)

        quick_field = quick_label = quick_choices = None
        if quick:
            quick_field, quick_label, quick_choices = quick

        context = {
            **self.admin_site.each_context(request),
            "title": f"Bulk add {opts.verbose_name_plural}",
            "opts": opts,
            "formset": formset,
            "changelist_url": changelist_url,
            "quick_field": quick_field,
            "quick_label": quick_label,
            "quick_choices": quick_choices,
        }
        html = Template(BULK_ADD_TEMPLATE).render(RequestContext(request, context))
        return HttpResponse(html)


# ---------------------------------------------------------------
# Tour Packages (bulk add)
# ---------------------------------------------------------------
class TourPackageBulkForm(BulkBaseForm):
    html_fields = ("description",)
    bullet_fields = ("highlights", "inclusions")

    class Meta:
        model = TourPackage
        fields = (
            "name", "package_type", "category", "duration", "price_from",
            "main_image", "description", "highlights", "inclusions",
        )
        widgets = {
            "name": forms.TextInput(attrs={"placeholder": "e.g. Munnar Getaway"}),
            "category": forms.TextInput(attrs={"placeholder": "e.g. South Kerala"}),
            "duration": forms.TextInput(attrs={"placeholder": "e.g. 3 Days / 2 Nights"}),
            "price_from": forms.NumberInput(attrs={"placeholder": "0.00", "step": "0.01", "style": "width:140px;"}),
            "description": forms.Textarea(attrs={"rows": 4, "placeholder": "Describe the package..."}),
            "highlights": forms.Textarea(attrs={"rows": 4, "placeholder": "One highlight per line"}),
            "inclusions": forms.Textarea(attrs={"rows": 4, "placeholder": "One inclusion per line"}),
        }


@admin.register(TourPackage)
class TourPackageAdmin(BulkAddMixin, ImagePreviewMixin, admin.ModelAdmin):
    preview_field = "main_image"
    rich_text_fields = ("description", "highlights", "inclusions")

    bulk_form = TourPackageBulkForm
    bulk_title_field = "name"
    bulk_image_field = "main_image"
    bulk_quick_choice = ("package_type", "Type", TourPackage.PACKAGE_TYPE_CHOICES)

    list_display = ("preview", "name", "package_type", "category", "duration", "price_from", "created_at")
    list_display_links = ("preview", "name")
    list_filter = ("package_type", "category", "created_at")
    list_editable = ("package_type", "category")
    search_fields = ("name", "category", "description")
    readonly_fields = ("slug", "preview_large", "created_at")
    date_hierarchy = "created_at"
    list_per_page = 25

    fieldsets = (
        ("Basic Info", {
            "fields": ("name", "slug", "package_type", "category", "duration", "price_from"),
        }),
        ("Image", {
            "fields": ("main_image", "preview_large"),
        }),
        ("Content", {
            "fields": ("description", "highlights", "inclusions"),
        }),
        ("Meta", {
            "fields": ("created_at",),
            "classes": ("collapse",),
        }),
    )


# ---------------------------------------------------------------
# Destinations (bulk add + extra images on the same page)
# ---------------------------------------------------------------
class DestinationImageInline(admin.TabularInline):
    model = DestinationImage
    extra = 3
    fields = ("image", "preview")
    readonly_fields = ("preview",)

    @admin.display(description="Preview")
    def preview(self, obj):
        return thumb(obj.image) if obj.pk else "-"


class DestinationBulkForm(BulkBaseForm):
    class Meta:
        model = Destination
        fields = ("name", "location", "destination_type", "image", "description")
        widgets = {
            "name": forms.TextInput(attrs={"placeholder": "e.g. Swiss Alps"}),
            "location": forms.TextInput(attrs={"placeholder": "e.g. Switzerland"}),
            "description": forms.Textarea(attrs={"rows": 4, "placeholder": "Describe the destination..."}),
        }


@admin.register(Destination)
class DestinationAdmin(BulkAddMixin, ImagePreviewMixin, admin.ModelAdmin):
    preview_field = "image"
    rich_text_fields = ("description",)

    bulk_form = DestinationBulkForm
    bulk_title_field = "name"
    bulk_quick_choice = ("destination_type", "Type", Destination.DESTINATION_TYPE_CHOICES)

    list_display = ("preview", "name", "location", "destination_type", "created_at")
    list_display_links = ("preview", "name")
    list_filter = ("destination_type", "created_at")
    list_editable = ("destination_type",)
    search_fields = ("name", "location", "description")
    readonly_fields = ("slug", "preview_large", "created_at")
    inlines = [DestinationImageInline]
    list_per_page = 25

    fieldsets = (
        ("Basic Info", {
            "fields": ("name", "slug", "location", "destination_type"),
        }),
        ("Main Image", {
            "fields": ("image", "preview_large"),
        }),
        ("Content", {
            "fields": ("description",),
        }),
        ("Meta", {
            "fields": ("created_at",),
            "classes": ("collapse",),
        }),
    )


# ---------------------------------------------------------------
# Destination Images (bulk add: pick the destination, add many photos)
# ---------------------------------------------------------------
class DestinationImageBulkForm(BulkBaseForm):
    html_fields = ()

    class Meta:
        model = DestinationImage
        fields = ("destination", "image")


@admin.register(DestinationImage)
class DestinationImageAdmin(BulkAddMixin, ImagePreviewMixin, admin.ModelAdmin):
    preview_field = "image"

    bulk_form = DestinationImageBulkForm
    bulk_title_field = None
    bulk_text_field = None

    def get_bulk_quick_choice(self, request):
        choices = [(d.pk, d.name) for d in Destination.objects.order_by("name")]
        return ("destination", "Destination", choices)

    list_display = ("preview", "destination", "created_at")
    list_filter = ("destination",)
    search_fields = ("destination__name",)
    autocomplete_fields = ("destination",)


# ---------------------------------------------------------------
# Gallery (Category + images on the same page, and bulk add)
# ---------------------------------------------------------------
class GalleryImageInline(admin.TabularInline):
    model = GalleryImage
    extra = 5
    fields = ("image", "title", "preview")
    readonly_fields = ("preview",)

    @admin.display(description="Preview")
    def preview(self, obj):
        return thumb(obj.image) if obj.pk else "-"


@admin.register(Category)
class CategoryAdmin(admin.ModelAdmin):
    list_display = ("name", "image_count", "created_at")
    search_fields = ("name",)
    inlines = [GalleryImageInline]

    @admin.display(description="Images")
    def image_count(self, obj):
        return obj.images.count()


class GalleryImageBulkForm(BulkBaseForm):
    html_fields = ()

    class Meta:
        model = GalleryImage
        fields = ("category", "title", "image")
        widgets = {
            "title": forms.TextInput(attrs={"placeholder": "Optional title"}),
        }


@admin.register(GalleryImage)
class GalleryImageAdmin(BulkAddMixin, ImagePreviewMixin, admin.ModelAdmin):
    preview_field = "image"

    bulk_form = GalleryImageBulkForm
    bulk_title_field = "title"
    bulk_text_field = None

    def get_bulk_quick_choice(self, request):
        choices = [(c.pk, c.name) for c in Category.objects.order_by("name")]
        return ("category", "Category", choices)

    list_display = ("preview", "title", "category", "uploaded_at")
    list_display_links = ("preview", "title")
    list_filter = ("category", "uploaded_at")
    search_fields = ("title", "category__name")
    autocomplete_fields = ("category",)
    list_per_page = 40


# ---------------------------------------------------------------
# Blogs (bulk add)
# ---------------------------------------------------------------
class BlogBulkForm(BulkBaseForm):
    class Meta:
        model = Blog
        fields = ("title", "image", "description")
        widgets = {
            "title": forms.TextInput(attrs={"placeholder": "Blog title"}),
            "description": forms.Textarea(attrs={"rows": 6, "placeholder": "Write the blog post..."}),
        }


@admin.register(Blog)
class BlogAdmin(BulkAddMixin, ImagePreviewMixin, admin.ModelAdmin):
    preview_field = "image"
    rich_text_fields = ("description",)

    bulk_form = BlogBulkForm
    bulk_title_field = "title"

    list_display = ("preview", "title", "created_at")
    list_display_links = ("preview", "title")
    search_fields = ("title", "description")
    readonly_fields = ("slug", "preview_large", "created_at")
    date_hierarchy = "created_at"
    list_per_page = 25

    fieldsets = (
        (None, {"fields": ("title", "slug")}),
        ("Image", {"fields": ("image", "preview_large")}),
        ("Content", {"fields": ("description",)}),
        ("Meta", {"fields": ("created_at",), "classes": ("collapse",)}),
    )


# ---------------------------------------------------------------
# Testimonials (bulk add)
# ---------------------------------------------------------------
class TestimonialBulkForm(BulkBaseForm):
    html_fields = ()

    class Meta:
        model = Testimonial
        fields = ("name", "image", "review")
        widgets = {
            "name": forms.TextInput(attrs={"placeholder": "Customer name"}),
            "review": forms.Textarea(attrs={"rows": 4, "placeholder": "What did they say?"}),
        }


@admin.register(Testimonial)
class TestimonialAdmin(BulkAddMixin, ImagePreviewMixin, admin.ModelAdmin):
    preview_field = "image"

    bulk_form = TestimonialBulkForm
    bulk_title_field = "name"
    bulk_text_field = "review"

    list_display = ("preview", "name", "short_review", "created_at")
    list_display_links = ("preview", "name")
    search_fields = ("name", "review")
    readonly_fields = ("preview_large", "created_at", "updated_at")

    fieldsets = (
        (None, {"fields": ("name", "review")}),
        ("Photo", {"fields": ("image", "preview_large")}),
        ("Meta", {"fields": ("created_at", "updated_at"), "classes": ("collapse",)}),
    )

    @admin.display(description="Review")
    def short_review(self, obj):
        text = obj.review or ""
        return text[:80] + ("..." if len(text) > 80 else "")


# ---------------------------------------------------------------
# Activities (bulk add)
# ---------------------------------------------------------------
class ActivityBulkForm(BulkBaseForm):
    class Meta:
        model = Activity
        fields = ("title", "order", "is_active", "image", "description")
        widgets = {
            "title": forms.TextInput(attrs={"placeholder": "e.g. River Rafting"}),
            "order": forms.NumberInput(attrs={"style": "width:100px;"}),
            "description": forms.Textarea(attrs={"rows": 5, "placeholder": "Describe the activity..."}),
        }


@admin.register(Activity)
class ActivityAdmin(BulkAddMixin, ImagePreviewMixin, admin.ModelAdmin):
    preview_field = "image"
    rich_text_fields = ("description",)

    bulk_form = ActivityBulkForm
    bulk_title_field = "title"

    list_display = ("preview", "title", "order", "is_active", "created_at")
    list_display_links = ("preview", "title")
    list_editable = ("order", "is_active")
    list_filter = ("is_active",)
    search_fields = ("title", "description")
    readonly_fields = ("slug", "preview_large", "created_at", "updated_at")

    fieldsets = (
        (None, {"fields": ("title", "slug", "order", "is_active")}),
        ("Image", {"fields": ("image", "preview_large")}),
        ("Content", {"fields": ("description",)}),
        ("Meta", {"fields": ("created_at", "updated_at"), "classes": ("collapse",)}),
    )


# ---------------------------------------------------------------
# Enquiries (incoming data: view only, no manual adding)
# ---------------------------------------------------------------
@admin.register(ContactMessage)
class ContactMessageAdmin(admin.ModelAdmin):
    list_display = ("first_name", "last_name", "phone", "email", "created_at")
    search_fields = ("first_name", "last_name", "phone", "email", "message")
    list_filter = ("created_at",)
    date_hierarchy = "created_at"
    readonly_fields = ("first_name", "last_name", "phone", "email", "message", "created_at")

    def has_add_permission(self, request):
        return False


@admin.register(BookingEnquiry)
class BookingEnquiryAdmin(admin.ModelAdmin):
    list_display = ("name", "phone", "package", "start_date", "end_date", "adults", "children", "created_at")
    search_fields = ("name", "phone", "package")
    list_filter = ("start_date", "created_at")
    date_hierarchy = "created_at"
    readonly_fields = ("created_at",)

    def has_add_permission(self, request):
        return False


# ---------------------------------------------------------------
# Admin site branding
# ---------------------------------------------------------------
admin.site.site_header = "Malabaroutes Admin"
admin.site.site_title = "Malabaroutes Admin"
admin.site.index_title = "Manage your website"