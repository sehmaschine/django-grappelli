# coding: utf-8

"""
Generic related lookups and autocompletes must keep the object id of an
existing object when the change form is loaded.

When the content type select has the related widget tools (add/change
links, e.g. if ContentType is registered with the admin site),
RelatedObjectLookups.js triggers "change" on it on page load to update the
links. The generic lookups clear the object id on "change" of the content
type, so they have to ignore a "change" which does not change it.

These are browser tests with Playwright. They are skipped if Playwright
(``pip install playwright``) or its Chromium (``playwright install
chromium``) is not installed, unless GRAPPELLI_BROWSER_TESTS=required is
set (then they fail).
"""

import os
import unittest
from unittest import mock

from django.conf import settings
from django.contrib import admin
from django.contrib.auth.models import Permission, User
from django.contrib.contenttypes.models import ContentType
from django.contrib.staticfiles.testing import StaticLiveServerTestCase
from django.test.utils import override_settings
from django.urls import include, path

from grappelli.tests.models import Bookmark, Category

try:
    from playwright.sync_api import Error as PlaywrightError
    from playwright.sync_api import sync_playwright
except ImportError:
    sync_playwright = None

GENERIC = {"generic": [["content_type", "object_id"]]}
BROWSER_TESTS_REQUIRED = os.environ.get("GRAPPELLI_BROWSER_TESTS") == "required"


class GenericLookupSite(admin.AdminSite):
    """
    The lookup views search the ModelAdmin in all admin sites, so the sites
    of this module only grant access while its tests run.
    """

    active = False

    def has_permission(self, request):
        return self.active and super().has_permission(request)


class BookmarkRelatedLookupAdmin(admin.ModelAdmin):
    fields = ("title", "content_type", "object_id")
    related_lookup_fields = GENERIC


class BookmarkAutocompleteAdmin(admin.ModelAdmin):
    fields = ("title", "content_type", "object_id")
    autocomplete_lookup_fields = GENERIC


related_site = GenericLookupSite(name="generic_related_admin")
related_site.register(Bookmark, BookmarkRelatedLookupAdmin)
related_site.register(ContentType)
related_site.register(User)

autocomplete_site = GenericLookupSite(name="generic_autocomplete_admin")
autocomplete_site.register(Bookmark, BookmarkAutocompleteAdmin)
autocomplete_site.register(ContentType)
autocomplete_site.register(User)

urlpatterns = [
    path("grappelli/", include("grappelli.urls")),
    path("related/", related_site.urls),
    path("autocomplete/", autocomplete_site.urls),
]

# test_project lists grappelli after django.contrib.admin, so Django's own
# admin templates (and widget templates, e.g. the related widget wrapper)
# would win; put grappelli first, as projects using grappelli do.
INSTALLED_APPS = ["grappelli"] + [app for app in settings.INSTALLED_APPS if app != "grappelli"]


class GenericLookupBrowserTestsMixin:

    site = None
    prefix = None

    @classmethod
    def setUpClass(cls):
        # the sync API of playwright runs an event loop in this thread
        env = mock.patch.dict(os.environ, {"DJANGO_ALLOW_ASYNC_UNSAFE": "true"})
        env.start()
        cls.addClassCleanup(env.stop)
        super().setUpClass()
        cls.playwright = sync_playwright().start()
        cls.addClassCleanup(cls.playwright.stop)
        try:
            cls.browser = cls.playwright.chromium.launch()
        except PlaywrightError as error:
            # skip only if chromium is not installed, other errors fail
            if BROWSER_TESTS_REQUIRED or "Executable doesn't exist" not in str(error):
                raise
            raise unittest.SkipTest("chromium for playwright is not installed")
        cls.addClassCleanup(cls.browser.close)
        cls.site.active = True
        cls.addClassCleanup(setattr, cls.site, "active", False)

    def setUp(self):
        self.superuser = User.objects.create_superuser("Superuser", "su@example.com", "su")
        self.bookmark = Bookmark.objects.create(
            title="Bookmark",
            content_type=ContentType.objects.get_for_model(User),
            object_id=self.superuser.pk,
        )
        self.page = self.browser.new_page()
        self.addCleanup(self.page.close)
        self.page.set_default_timeout(10000)
        self.errors = []
        self.page.on("pageerror", lambda error: self.errors.append(str(error)))

    def login(self, username, password):
        self.page.goto("%s/%s/login/" % (self.live_server_url, self.prefix))
        self.page.fill("#id_username", username)
        self.page.fill("#id_password", password)
        with self.page.expect_navigation():
            self.page.click("input[type=submit]")

    def open_change_form(self, username="Superuser", password="su"):
        self.login(username, password)
        self.page.goto("%s/%s/grappelli/bookmark/%s/change/" % (self.live_server_url, self.prefix, self.bookmark.pk))

    def wait_for_label(self, label):
        """Wait until the lookup shows the label of the object."""
        self.page.wait_for_function("(label) => (%s || '').trim() === label" % self.label_js, arg=label)

    def assert_object_id_is_kept(self):
        self.wait_for_label("Superuser")
        self.assertEqual(self.page.input_value("#id_object_id"), str(self.superuser.pk))
        self.assertEqual(self.errors, [])

    def test_object_id_is_kept(self):
        self.open_change_form()
        self.assertEqual(self.page.locator(".grp-related-widget-tools").count(), 1)
        self.assert_object_id_is_kept()

    def test_change_without_changing_the_content_type(self):
        """A "change" triggered by another script keeps the object id."""
        self.open_change_form()
        self.wait_for_label("Superuser")
        self.page.evaluate("grp.jQuery('#id_content_type').trigger('change')")
        self.assertEqual(self.page.input_value("#id_object_id"), str(self.superuser.pk))

    def test_save_keeps_relation(self):
        self.open_change_form()
        self.wait_for_label("Superuser")
        self.page.fill("#id_title", "Bookmark (changed)")
        with self.page.expect_navigation():
            self.page.click("input[name=_save]")
        self.assertTrue(self.page.url.endswith("/%s/grappelli/bookmark/" % self.prefix), self.page.url)
        self.bookmark.refresh_from_db()
        self.assertEqual(self.bookmark.title, "Bookmark (changed)")
        self.assertEqual(self.bookmark.content_type, ContentType.objects.get_for_model(User))
        self.assertEqual(self.bookmark.object_id, self.superuser.pk)

    def test_changing_the_content_type_clears_object_id(self):
        self.open_change_form()
        self.assert_object_id_is_kept()
        self.page.select_option("#id_content_type", str(ContentType.objects.get_for_model(Category).pk))
        self.assertEqual(self.page.input_value("#id_object_id"), "")

    def test_related_links_are_updated(self):
        """The links of the content type select are still updated."""
        self.open_change_form()
        change_link = self.page.locator("#change_id_content_type")
        user = ContentType.objects.get_for_model(User)
        self.assertIn("/contenttype/%s/change/" % user.pk, change_link.get_attribute("href") or "")
        category = ContentType.objects.get_for_model(Category)
        self.page.select_option("#id_content_type", str(category.pk))
        self.assertIn("/contenttype/%s/change/" % category.pk, change_link.get_attribute("href") or "")

    def create_editor(self, *codenames):
        editor = User.objects.create_user("Editor", "editor@example.com", "editor", is_staff=True)
        editor.user_permissions.add(*Permission.objects.filter(content_type__model="bookmark"))
        editor.user_permissions.add(*Permission.objects.filter(codename__in=("view_user",) + codenames))

    def test_add_permission_for_content_types(self):
        """The add permission for ContentType is enough for the tools."""
        self.create_editor("add_contenttype")
        self.open_change_form("Editor", "editor")
        self.assertEqual(self.page.locator(".grp-related-widget-tools").count(), 1)
        self.assert_object_id_is_kept()

    def test_without_related_widget_tools(self):
        """A staff user without permissions for ContentType gets no tools."""
        self.create_editor()
        self.open_change_form("Editor", "editor")
        self.assertEqual(self.page.locator(".grp-related-widget-tools").count(), 0)
        self.assert_object_id_is_kept()


@unittest.skipIf(sync_playwright is None, "playwright is not installed")
@override_settings(ROOT_URLCONF=__name__, INSTALLED_APPS=INSTALLED_APPS)
class GenericRelatedLookupBrowserTests(GenericLookupBrowserTestsMixin, StaticLiveServerTestCase):
    site = related_site
    prefix = "related"
    label_js = "document.querySelector('.grp-placeholder-label')?.textContent.replace('\\u200e', '')"


@unittest.skipIf(sync_playwright is None, "playwright is not installed")
@override_settings(ROOT_URLCONF=__name__, INSTALLED_APPS=INSTALLED_APPS)
class GenericAutocompleteBrowserTests(GenericLookupBrowserTestsMixin, StaticLiveServerTestCase):
    site = autocomplete_site
    prefix = "autocomplete"
    label_js = "document.querySelector('#id_object_id-autocomplete')?.value"
