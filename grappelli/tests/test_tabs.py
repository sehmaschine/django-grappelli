# coding: utf-8

import os
import re

from django.conf import settings
from django.contrib import admin
from django.contrib.auth.models import User
from django.test import TestCase
from django.test.utils import override_settings
from django.urls import include, path, reverse

import grappelli
from grappelli.tests.models import Category, Entry

site = admin.AdminSite(name="tabs_admin")


class EntryInline(admin.TabularInline):
    model = Entry
    fk_name = "category"
    fields = ("title", "date", "user")
    extra = 0


class SpecialEntryInline(EntryInline):
    """A subclass, as built e.g. per object in get_inlines()."""


class CategoryTabsAdmin(admin.ModelAdmin):
    fieldsets = (
        (None, {"fields": ("name",)}),
    )
    inlines = [SpecialEntryInline]
    grp_tabs = (
        ("General", (None,)),
        ("Entries", (EntryInline,)),
        ("Nothing here", ("No such fieldset",)),
    )


site.register(Category, CategoryTabsAdmin)

urlpatterns = [
    path("grappelli/", include("grappelli.urls")),
    path("admin/", site.urls),
]


# test_project lists grappelli after django.contrib.admin, so Django's own
# admin templates would win; put grappelli's templates first.
TEMPLATES = [dict(settings.TEMPLATES[0], DIRS=[os.path.join(os.path.dirname(grappelli.__file__), "templates")])]


@override_settings(ROOT_URLCONF="grappelli.tests.test_tabs", TEMPLATES=TEMPLATES)
class ChangeFormTabsTests(TestCase):

    def setUp(self):
        self.user = User.objects.create_superuser("Superuser", "su@example.com", "su")
        self.client.force_login(self.user)
        self.category = Category.objects.create(name="Category No. 1")

    def change_url(self):
        return reverse("tabs_admin:grappelli_category_change", args=[self.category.pk])

    def tab_slugs(self, response):
        return re.findall(r'data-grp-tab="([^"]+)"', response.content.decode())

    def test_tabs_render(self):
        response = self.client.get(self.change_url())
        content = response.content.decode()
        # empty tabs are dropped
        self.assertEqual(self.tab_slugs(response), ["general", "entries"])
        self.assertNotContains(response, "Nothing here")
        self.assertContains(response, 'data-grp-tabs-active=""')
        # the inline (a subclass of EntryInline) is rendered once, inside its panel
        self.assertContains(response, 'id="entries-group"', count=1)
        self.assertLess(content.index('id="grp-tabpanel-entries"'), content.index('id="entries-group"'))
        self.assertLess(content.index('id="grp-tabpanel-general"'), content.index('id="id_name"'))
        self.assertLess(content.index('id="id_name"'), content.index('id="grp-tabpanel-entries"'))

    def test_error_tab_is_active(self):
        response = self.client.post(self.change_url(), {
            "name": "",
            "entries-TOTAL_FORMS": "0",
            "entries-INITIAL_FORMS": "0",
        })
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'data-grp-tabs-active="general"')
        self.assertContains(response, "grp-tab-has-errors", count=1)
        self.assertContains(response, 'class="grp-tab grp-tab-has-errors" role="tab" aria-controls="grp-tabpanel-general"')

    def test_without_tabs(self):
        CategoryTabsAdmin.grp_tabs = None
        try:
            response = self.client.get(self.change_url())
        finally:
            del CategoryTabsAdmin.grp_tabs
        self.assertNotContains(response, "grp-tabs-nav")
        self.assertContains(response, 'id="entries-group"', count=1)

    def test_get_grp_tabs(self):
        def get_grp_tabs(request, obj=None):
            self.assertEqual(obj, self.category)
            return (("Only", (None, EntryInline)),)

        model_admin = site._registry[Category]
        model_admin.get_grp_tabs = get_grp_tabs
        try:
            response = self.client.get(self.change_url())
        finally:
            del model_admin.get_grp_tabs
        self.assertEqual(self.tab_slugs(response), ["only"])
