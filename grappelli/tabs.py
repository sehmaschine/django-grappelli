# coding: utf-8
"""
Tabs for the change form.

A ModelAdmin opts in with ``grp_tabs`` (or ``get_grp_tabs(request, obj)``)::

    class UniversityAdmin(admin.ModelAdmin):
        fieldsets = (
            (None, {"fields": ("name", "slug")}),
            ("Appearance", {"fields": ("logo", "theme")}),
            ("ORCID", {"fields": ("orcid_client_id",)}),
        )
        inlines = [ContactInline]
        grp_tabs = (
            ("General", (None, ContactInline)),
            ("Appearance", ("Appearance",)),
            ("Integrations", ("ORCID",)),
        )

Each tab is ``(label, items)``. An item is matched against

* the fieldsets: ``None`` or a fieldset title (as given in ``fieldsets``),
* the inlines: an ``InlineModelAdmin`` subclass (subclasses match too) or the
  formset prefix (e.g. ``"contact_set"``).

A fieldset or inline belongs to the first tab that names it. Anything no tab
names is rendered outside the tabs: fieldsets above them, inlines below them.
Tabs that end up empty (e.g. ``get_fieldsets`` dropped all their fieldsets
for the current user) are not shown.
"""

from django.contrib.admin.options import InlineModelAdmin
from django.utils.text import slugify


class ChangeFormTab:
    def __init__(self, label, slug):
        self.label = label
        self.slug = slug
        self.fieldsets = []
        self.inline_admin_formsets = []
        self.has_errors = False

    def __bool__(self):
        return bool(self.fieldsets or self.inline_admin_formsets)

    def __repr__(self):
        return "<ChangeFormTab %s>" % self.slug


class ChangeFormTabs:
    def __init__(self, tabs, fieldsets, inline_admin_formsets):
        self.tabs = tabs
        # Fieldsets and inlines that no tab claims.
        self.fieldsets = fieldsets
        self.inline_admin_formsets = inline_admin_formsets

    def __iter__(self):
        return iter(self.tabs)

    def __len__(self):
        return len(self.tabs)

    def __bool__(self):
        return bool(self.tabs)

    @property
    def active(self):
        """Slug of the first tab with errors, or an empty string."""
        for tab in self.tabs:
            if tab.has_errors:
                return tab.slug
        return ""


def _flatten(fields):
    for field in fields:
        if isinstance(field, (list, tuple)):
            yield from _flatten(field)
        else:
            yield field


def _fieldset_has_errors(fieldset):
    form = fieldset.form
    if not form.is_bound:
        return False
    errors = form.errors
    return any(name in errors for name in _flatten(fieldset.fields))


def _inline_has_errors(inline_admin_formset):
    formset = inline_admin_formset.formset
    if not formset.is_bound:
        return False
    return formset.total_error_count() > 0


def _matches_fieldset(item, fieldset):
    if item is None:
        return fieldset.name is None
    if isinstance(item, str) and fieldset.name is not None:
        return str(fieldset.name) == item
    return False


def _matches_inline(item, inline_admin_formset):
    if isinstance(item, type) and issubclass(item, InlineModelAdmin):
        return isinstance(inline_admin_formset.opts, item)
    if isinstance(item, str):
        return inline_admin_formset.formset.prefix == item
    return False


def _unique_slug(label, index, taken):
    base = slugify(str(label)) or str(index + 1)
    slug, n = base, 2
    while slug in taken:
        slug = "%s-%d" % (base, n)
        n += 1
    taken.add(slug)
    return slug


def get_tab_definitions(model_admin, request=None, obj=None):
    getter = getattr(model_admin, "get_grp_tabs", None)
    if getter is not None:
        return getter(request, obj)
    return getattr(model_admin, "grp_tabs", None)


def build_changeform_tabs(definitions, fieldsets, inline_admin_formsets):
    """
    Distribute ``fieldsets`` (``admin.helpers.Fieldset``) and
    ``inline_admin_formsets`` over the tabs in ``definitions``.
    Returns ``None`` when there is nothing to put into tabs.
    """
    if not definitions:
        return None

    remaining_fieldsets = list(fieldsets)
    remaining_inlines = list(inline_admin_formsets)
    tabs, taken = [], set()

    for index, (label, items) in enumerate(definitions):
        tab = ChangeFormTab(label, _unique_slug(label, index, taken))
        for item in items:
            for fieldset in [f for f in remaining_fieldsets if _matches_fieldset(item, f)]:
                remaining_fieldsets.remove(fieldset)
                tab.fieldsets.append(fieldset)
                tab.has_errors = tab.has_errors or _fieldset_has_errors(fieldset)
            for inline in [i for i in remaining_inlines if _matches_inline(item, i)]:
                remaining_inlines.remove(inline)
                tab.inline_admin_formsets.append(inline)
                tab.has_errors = tab.has_errors or _inline_has_errors(inline)
        if tab:
            tabs.append(tab)

    if not tabs:
        return None
    return ChangeFormTabs(tabs, remaining_fieldsets, remaining_inlines)
