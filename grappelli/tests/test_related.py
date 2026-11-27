# coding: utf-8

import json
from unittest import mock

from django.contrib import admin
from django.contrib.admin.widgets import url_params_from_lookup_dict
from django.contrib.auth.models import Permission, User
from django.contrib.contenttypes.models import ContentType
from django.db.models import Count
from django.test import TestCase
from django.test.utils import override_settings
from django.urls import reverse
from django.utils import timezone, translation
from django.utils.http import urlencode

from grappelli.tests.models import Category, Entry


@override_settings(GRAPPELLI_AUTOCOMPLETE_LIMIT=10)
@override_settings(GRAPPELLI_AUTOCOMPLETE_SEARCH_FIELDS={})
@override_settings(ROOT_URLCONF="grappelli.tests.urls")
class RelatedTests(TestCase):

    def setUp(self):
        """
        Create users, categories and entries
        """
        self.superuser_1 = User.objects.create_superuser('Superuser001', 'superuser001@example.com', 'superuser001')
        self.editor_1 = User.objects.create_user('Editor001', 'editor001@example.com', 'editor001')
        self.editor_1.is_staff = True
        self.editor_1.save()
        self.user_1 = User.objects.create_user('User001', 'user001@example.com', 'user001')
        self.user_1.is_staff = False
        self.user_1.save()

        # add categories
        for i in range(100):
            Category.objects.create(name="Category No %s" % (i))

        # add entries
        self.entry_superuser = Entry.objects.create(title="Entry Superuser",
                                                    date=timezone.now(),
                                                    user=self.superuser_1)
        self.entry_editor = Entry.objects.create(title="Entry Editor",
                                                 date=timezone.now(),
                                                 user=self.editor_1)
        # set to en to check error messages
        translation.activate("en")

        # limit_choices_to of foreign keys pointing to Category
        # (only these filters are allowed with query_string)
        patcher = mock.patch.object(Category._meta, "related_fkey_lookups", [
            {"id__gte": 99},
            {"id__lte": 3},
            {"id__in": [99, 100]},
            {"name__icontains": "99"},
            {"name__icontains": "Category"},
        ])
        patcher.start()
        self.addCleanup(patcher.stop)

    def test_setup(self):
        """
        Test setup
        """
        self.assertEqual(User.objects.all().count(), 3)
        self.assertEqual(Category.objects.all().count(), 100)
        self.assertEqual(Entry.objects.all().count(), 2)

    def test_related_lookup(self):
        """
        Test related lookup
        """
        self.client.login(username="User001", password="user001")
        response = self.client.get(reverse("grp_related_lookup"))
        self.assertEqual(response.status_code, 403)

        self.client.login(username="Superuser001", password="superuser001")
        response = self.client.get(reverse("grp_related_lookup"))
        self.assertEqual(response.status_code, 200)
        self.assertJSONEqual(response.content.decode('utf-8'), [{"value": None, "label": ""}])

        # ok
        response = self.client.get("%s?object_id=1&app_label=%s&model_name=%s" % (reverse("grp_related_lookup"), "grappelli", "category"))
        self.assertEqual(response.status_code, 200)
        self.assertJSONEqual(response.content.decode('utf-8'), [{"value": "1", "label": "Category No 0 (1)", "safe": False}])

        # ok (to_field)
        response = self.client.get("%s?object_id=1&to_field=id&app_label=%s&model_name=%s" % (reverse("grp_related_lookup"), "grappelli", "category"))
        self.assertEqual(response.status_code, 200)
        self.assertJSONEqual(response.content.decode('utf-8'), [{"value": "1", "label": "Category No 0 (1)", "safe": False}])

        # ok (to_field)
        response = self.client.get("%s?object_id=Category+No+0&to_field=name&app_label=%s&model_name=%s" % (reverse("grp_related_lookup"), "grappelli", "category"))
        self.assertEqual(response.status_code, 200)
        self.assertJSONEqual(response.content.decode('utf-8'), [{"value": "Category No 0", "label": "Category No 0 (1)", "safe": False}])

        # wrong object_id
        response = self.client.get("%s?object_id=10000&app_label=%s&model_name=%s" % (reverse("grp_related_lookup"), "grappelli", "category"))
        self.assertEqual(response.status_code, 200)
        self.assertJSONEqual(response.content.decode('utf-8'), [{"value": "10000", "label": "?", "safe": False}])

        # wrong object_id (to_field)
        response = self.client.get("%s?object_id=xxx&to_field=name&app_label=%s&model_name=%s" % (reverse("grp_related_lookup"), "grappelli", "category"))
        self.assertEqual(response.status_code, 200)
        self.assertJSONEqual(response.content.decode('utf-8'), [{"value": "xxx", "label": "?", "safe": False}])

        # filtered queryset (single filter) fails
        response = self.client.get("%s?object_id=1&app_label=%s&model_name=%s&query_string=id__gte=99" % (reverse("grp_related_lookup"), "grappelli", "category"))
        self.assertEqual(response.status_code, 200)
        self.assertJSONEqual(response.content.decode('utf-8'), [{"value": "1", "label": "?", "safe": False}])

        # filtered queryset (single filter) works
        response = self.client.get("%s?object_id=100&app_label=%s&model_name=%s&query_string=id__gte=99" % (reverse("grp_related_lookup"), "grappelli", "category"))
        self.assertEqual(response.status_code, 200)
        self.assertJSONEqual(response.content.decode('utf-8'), [{"value": "100", "label": "Category No 99 (100)", "safe": False}])

        # filtered queryset (IN statement) fails
        query_params = {
            "object_id": 1,
            "app_label": "grappelli",
            "model_name": "category",
            "query_string": urlencode(url_params_from_lookup_dict({"id__in": [99, 100]}))
        }
        query_string = urlencode(query_params)
        response = self.client.get("%s?%s" % (reverse("grp_related_lookup"), query_string))
        self.assertEqual(response.status_code, 200)
        self.assertJSONEqual(response.content.decode('utf-8'), [{"value": "1", "label": "?", "safe": False}])

        # filtered queryset (IN statement) works
        query_params = {
            "object_id": 100,
            "app_label": "grappelli",
            "model_name": "category",
            "query_string": urlencode(url_params_from_lookup_dict({"id__in": [99, 100]}))
        }
        query_string = urlencode(query_params)
        response = self.client.get("%s?%s" % (reverse("grp_related_lookup"), query_string))
        self.assertEqual(response.status_code, 200)
        self.assertJSONEqual(response.content.decode('utf-8'), [{"value": "100", "label": "Category No 99 (100)", "safe": False}])

        # filtered queryset (multiple filters) fails
        response = self.client.get("%s?object_id=1&app_label=%s&model_name=%s&query_string=name__icontains=99:id__gte=99" % (reverse("grp_related_lookup"), "grappelli", "category"))
        self.assertEqual(response.status_code, 200)
        self.assertJSONEqual(response.content.decode('utf-8'), [{"value": "1", "label": "?", "safe": False}])

        # filtered queryset (multiple filters) works
        response = self.client.get("%s?object_id=100&app_label=%s&model_name=%s&query_string=name__icontains=99:id__gte=99" % (reverse("grp_related_lookup"), "grappelli", "category"))
        self.assertEqual(response.status_code, 200)
        self.assertJSONEqual(response.content.decode('utf-8'), [{"value": "100", "label": "Category No 99 (100)", "safe": False}])

        # custom queryset (Superuser)
        response = self.client.get("%s?object_id=1&app_label=%s&model_name=%s" % (reverse("grp_related_lookup"), "grappelli", "entry"))
        self.assertEqual(response.status_code, 200)
        self.assertJSONEqual(response.content.decode('utf-8'), [{"value": "1", "label": "Entry Superuser", "safe": False}])
        response = self.client.get("%s?object_id=2&app_label=%s&model_name=%s" % (reverse("grp_related_lookup"), "grappelli", "entry"))
        self.assertEqual(response.status_code, 200)
        self.assertJSONEqual(response.content.decode('utf-8'), [{"value": "2", "label": "Entry Editor", "safe": False}])

        # custom queryset (Editor without view permission)
        self.client.login(username="Editor001", password="editor001")
        response = self.client.get("%s?object_id=2&app_label=%s&model_name=%s" % (reverse("grp_related_lookup"), "grappelli", "entry"))
        self.assertEqual(response.status_code, 200)
        self.assertJSONEqual(response.content.decode('utf-8'), [{"value": None, "label": ""}])

        # custom queryset (Editor with view permission)
        # the custom admin queryset limits the entries to the logged in user
        self.editor_1.user_permissions.add(Permission.objects.get(codename="view_entry"))
        response = self.client.get("%s?object_id=1&app_label=%s&model_name=%s" % (reverse("grp_related_lookup"), "grappelli", "entry"))
        self.assertEqual(response.status_code, 200)
        self.assertJSONEqual(response.content.decode('utf-8'), [{"value": "1", "label": "?", "safe": False}])
        response = self.client.get("%s?object_id=2&app_label=%s&model_name=%s" % (reverse("grp_related_lookup"), "grappelli", "entry"))
        self.assertEqual(response.status_code, 200)
        self.assertJSONEqual(response.content.decode('utf-8'), [{"value": "2", "label": "Entry Editor", "safe": False}])

        # wrong app_label/model_name
        response = self.client.get("%s?object_id=1&app_label=false&model_name=false" % (reverse("grp_related_lookup")))
        self.assertEqual(response.status_code, 200)
        self.assertJSONEqual(response.content.decode('utf-8'), [{"value": None, "label": ""}])
        response = self.client.get("%s?object_id=&app_label=false&model_name=false" % (reverse("grp_related_lookup")))
        self.assertEqual(response.status_code, 200)
        self.assertJSONEqual(response.content.decode('utf-8'), [{"value": None, "label": ""}])

    def test_m2m_lookup(self):
        """
        Test M2M lookup
        """
        self.client.login(username="User001", password="user001")
        response = self.client.get(reverse("grp_related_lookup"))
        self.assertEqual(response.status_code, 403)

        self.client.login(username="Superuser001", password="superuser001")
        response = self.client.get(reverse("grp_related_lookup"))
        self.assertEqual(response.status_code, 200)
        self.assertJSONEqual(response.content.decode('utf-8'), [{"value": None, "label": ""}])

        # ok (single)
        response = self.client.get("%s?object_id=1&app_label=%s&model_name=%s" % (reverse("grp_m2m_lookup"), "grappelli", "category"))
        self.assertEqual(response.status_code, 200)
        self.assertJSONEqual(response.content.decode('utf-8'), [{"value": "1", "label": "Category No 0 (1)", "safe": False}])

        # wrong object_id (single)
        response = self.client.get("%s?object_id=10000&app_label=%s&model_name=%s" % (reverse("grp_m2m_lookup"), "grappelli", "category"))
        self.assertEqual(response.status_code, 200)
        self.assertJSONEqual(response.content.decode('utf-8'), [{"value": "10000", "label": "?", "safe": False}])

        # ok (multiple)
        response = self.client.get("%s?object_id=1,2,3&app_label=%s&model_name=%s" % (reverse("grp_m2m_lookup"), "grappelli", "category"))
        self.assertEqual(response.status_code, 200)
        self.assertJSONEqual(response.content.decode('utf-8'), [{"value": "1", "label": "Category No 0 (1)", "safe": False}, {"value": "2", "label": "Category No 1 (2)", "safe": False}, {"value": "3", "label": "Category No 2 (3)", "safe": False}])

        # wrong object_id (multiple)
        response = self.client.get("%s?object_id=1,10000,3&app_label=%s&model_name=%s" % (reverse("grp_m2m_lookup"), "grappelli", "category"))
        self.assertEqual(response.status_code, 200)
        self.assertJSONEqual(response.content.decode('utf-8'), [{"value": "1", "label": "Category No 0 (1)", "safe": False}, {"value": "10000", "label": "?", "safe": False}, {"value": "3", "label": "Category No 2 (3)", "safe": False}])

        # filtered queryset (single filter) fails
        response = self.client.get("%s?object_id=1,2,3&app_label=%s&model_name=%s&query_string=id__gte=99" % (reverse("grp_m2m_lookup"), "grappelli", "category"))
        self.assertEqual(response.status_code, 200)
        self.assertJSONEqual(response.content.decode('utf-8'), [{"value": "1", "label": "?", "safe": False}, {"value": "2", "label": "?", "safe": False}, {"value": "3", "label": "?", "safe": False}])

        # filtered queryset (single filter) works
        response = self.client.get("%s?object_id=1,2,3&app_label=%s&model_name=%s&query_string=id__lte=3" % (reverse("grp_m2m_lookup"), "grappelli", "category"))
        self.assertEqual(response.status_code, 200)
        self.assertJSONEqual(response.content.decode('utf-8'), [{"value": "1", "label": "Category No 0 (1)", "safe": False}, {"value": "2", "label": "Category No 1 (2)", "safe": False}, {"value": "3", "label": "Category No 2 (3)", "safe": False}])

        # filtered queryset (multiple filters) fails
        response = self.client.get("%s?object_id=1,2,3&app_label=%s&model_name=%s&query_string=name__icontains=99:id__gte=99" % (reverse("grp_m2m_lookup"), "grappelli", "category"))
        self.assertEqual(response.status_code, 200)
        self.assertJSONEqual(response.content.decode('utf-8'), [{"value": "1", "label": "?", "safe": False}, {"value": "2", "label": "?", "safe": False}, {"value": "3", "label": "?", "safe": False}])

        # filtered queryset (multiple filters) works
        response = self.client.get("%s?object_id=1,2,3&app_label=%s&model_name=%s&query_string=name__icontains=Category:id__lte=3" % (reverse("grp_m2m_lookup"), "grappelli", "category"))
        self.assertEqual(response.status_code, 200)
        self.assertJSONEqual(response.content.decode('utf-8'), [{"value": "1", "label": "Category No 0 (1)", "safe": False}, {"value": "2", "label": "Category No 1 (2)", "safe": False}, {"value": "3", "label": "Category No 2 (3)", "safe": False}])

    def test_autocomplete_lookup(self):
        """
        Test autocomplete lookup
        """
        self.client.login(username="User001", password="user001")
        response = self.client.get(reverse("grp_related_lookup"))
        self.assertEqual(response.status_code, 403)

        self.client.login(username="Superuser001", password="superuser001")
        response = self.client.get(reverse("grp_related_lookup"))
        self.assertEqual(response.status_code, 200)
        self.assertJSONEqual(response.content.decode('utf-8'), [{"value": None, "label": ""}])

        # term not found
        response = self.client.get("%s?term=XXXXXXXXXX&app_label=%s&model_name=%s" % (reverse("grp_autocomplete_lookup"), "grappelli", "category"))
        self.assertEqual(response.status_code, 200)
        self.assertJSONEqual(response.content.decode('utf-8'), [{"value": None, "label": "0 results"}])

        # ok (99 finds the id and the title, therefore 2 results)
        response = self.client.get("%s?term=Category No 99&app_label=%s&model_name=%s" % (reverse("grp_autocomplete_lookup"), "grappelli", "category"))
        self.assertEqual(response.status_code, 200)
        self.assertJSONEqual(response.content.decode('utf-8'), [{"value": 99, "label": "Category No 98 (99)"}, {"value": 100, "label": "Category No 99 (100)"}])

        # filtered queryset (single filter)
        response = self.client.get("%s?term=Category&app_label=%s&model_name=%s&query_string=id__gte=99" % (reverse("grp_autocomplete_lookup"), "grappelli", "category"))
        self.assertEqual(response.status_code, 200)
        self.assertJSONEqual(response.content.decode('utf-8'), [{"value": 99, "label": "Category No 98 (99)"}, {"value": 100, "label": "Category No 99 (100)"}])

        # filtered queryset (multiple filters)
        response = self.client.get("%s?term=Category&app_label=%s&model_name=%s&query_string=name__icontains=99:id__gte=99" % (reverse("grp_autocomplete_lookup"), "grappelli", "category"))
        self.assertEqual(response.status_code, 200)
        self.assertJSONEqual(response.content.decode('utf-8'), [{"value": 100, "label": "Category No 99 (100)"}])

    def get_category(self, number):
        return Category.objects.get(name="Category No %s" % number)

    def test_lookup_permissions(self):
        """
        Test that lookups respect the admin registry and permissions
        """
        empty = [{"value": None, "label": ""}]
        no_results = [{"value": None, "label": "0 results"}]
        content_type = ContentType.objects.first()
        entry = self.entry_superuser
        entry_result = [{"value": str(entry.pk), "label": "Entry Superuser", "safe": False}]
        category = self.get_category(0)

        self.client.login(username="Superuser001", password="superuser001")

        # model not registered with any admin site
        response = self.client.get("%s?object_id=%s&app_label=%s&model_name=%s" % (reverse("grp_related_lookup"), content_type.pk, "contenttypes", "contenttype"))
        self.assertEqual(response.status_code, 200)
        self.assertJSONEqual(response.content.decode('utf-8'), empty)
        response = self.client.get("%s?object_id=%s&app_label=%s&model_name=%s" % (reverse("grp_m2m_lookup"), content_type.pk, "contenttypes", "contenttype"))
        self.assertEqual(response.status_code, 200)
        self.assertJSONEqual(response.content.decode('utf-8'), empty)
        response = self.client.get("%s?term=auth&app_label=%s&model_name=%s" % (reverse("grp_autocomplete_lookup"), "contenttypes", "contenttype"))
        self.assertEqual(response.status_code, 200)
        self.assertJSONEqual(response.content.decode('utf-8'), no_results)

        # query_string spanning relations is ignored
        response = self.client.get("%s?object_id=%s&app_label=%s&model_name=%s&query_string=user__password__startswith=xxx" % (reverse("grp_related_lookup"), entry.pk, "grappelli", "entry"))
        self.assertEqual(response.status_code, 200)
        self.assertJSONEqual(response.content.decode('utf-8'), entry_result)
        response = self.client.get("%s?object_id=%s&app_label=%s&model_name=%s&query_string=user__username=xxx" % (reverse("grp_related_lookup"), entry.pk, "grappelli", "entry"))
        self.assertEqual(response.status_code, 200)
        self.assertJSONEqual(response.content.decode('utf-8'), entry_result)

        # query_string with a lookup which is not allowed is ignored
        response = self.client.get("%s?object_id=%s&app_label=%s&model_name=%s&query_string=title__startswith=xxx" % (reverse("grp_related_lookup"), entry.pk, "grappelli", "entry"))
        self.assertEqual(response.status_code, 200)
        self.assertJSONEqual(response.content.decode('utf-8'), entry_result)

        # query_string with a local field not defined with limit_choices_to is ignored
        response = self.client.get("%s?object_id=%s&app_label=%s&model_name=%s&query_string=user=%s" % (reverse("grp_related_lookup"), entry.pk, "grappelli", "entry", self.editor_1.pk))
        self.assertEqual(response.status_code, 200)
        self.assertJSONEqual(response.content.decode('utf-8'), entry_result)

        # query_string with a lookup from limit_choices_to, but another value, is ignored
        response = self.client.get("%s?object_id=%s&app_label=%s&model_name=%s&query_string=name__icontains=1" % (reverse("grp_related_lookup"), category.pk, "grappelli", "category"))
        self.assertEqual(response.status_code, 200)
        self.assertJSONEqual(response.content.decode('utf-8'), [{"value": str(category.pk), "label": "Category No 0 (%s)" % category.pk, "safe": False}])

        # to_field which is not allowed
        response = self.client.get("%s?object_id=Entry+Superuser&to_field=title&app_label=%s&model_name=%s" % (reverse("grp_related_lookup"), "grappelli", "entry"))
        self.assertEqual(response.status_code, 200)
        self.assertJSONEqual(response.content.decode('utf-8'), empty)

        # staff user without any permissions
        self.client.login(username="Editor001", password="editor001")
        response = self.client.get("%s?object_id=%s&app_label=%s&model_name=%s" % (reverse("grp_related_lookup"), self.superuser_1.pk, "auth", "user"))
        self.assertEqual(response.status_code, 200)
        self.assertJSONEqual(response.content.decode('utf-8'), empty)
        response = self.client.get("%s?object_id=%s,%s&app_label=%s&model_name=%s" % (reverse("grp_m2m_lookup"), category.pk, self.get_category(1).pk, "grappelli", "category"))
        self.assertEqual(response.status_code, 200)
        self.assertJSONEqual(response.content.decode('utf-8'), empty)
        response = self.client.get("%s?term=Category&app_label=%s&model_name=%s" % (reverse("grp_autocomplete_lookup"), "grappelli", "category"))
        self.assertEqual(response.status_code, 200)
        self.assertJSONEqual(response.content.decode('utf-8'), no_results)

    def test_lookup_admin_site_permission(self):
        """
        Test that lookups respect AdminSite.has_permission
        """
        class SuperuserAdminSite(admin.AdminSite):
            def has_permission(self, request):
                return request.user.is_active and request.user.is_superuser

        superuser_site = SuperuserAdminSite(name="superuser_site")
        superuser_site.register(ContentType)
        self.addCleanup(superuser_site.unregister, ContentType)

        content_type = ContentType.objects.first()
        url = "%s?object_id=%s&app_label=%s&model_name=%s" % (reverse("grp_related_lookup"), content_type.pk, "contenttypes", "contenttype")

        # superuser may access the admin site
        self.client.login(username="Superuser001", password="superuser001")
        response = self.client.get(url)
        self.assertEqual(response.status_code, 200)
        self.assertEqual(json.loads(response.content.decode("utf-8"))[0]["value"], str(content_type.pk))

        # editor has the view permission, but may not access the admin site
        self.editor_1.user_permissions.add(Permission.objects.get(codename="view_contenttype"))
        self.client.login(username="Editor001", password="editor001")
        response = self.client.get(url)
        self.assertEqual(response.status_code, 200)
        self.assertJSONEqual(response.content.decode('utf-8'), [{"value": None, "label": ""}])

    def test_lookup_m2m_limit_choices_to(self):
        """
        Test that limit_choices_to of many-to-many fields is applied with query_string
        """
        self.client.login(username="Superuser001", password="superuser001")
        query_string = "name__startswith=Category+No+4"
        other, category = self.get_category(0), self.get_category(4)

        # related/m2m lookup
        response = self.client.get("%s?object_id=%s&app_label=%s&model_name=%s&query_string=%s" % (reverse("grp_m2m_lookup"), other.pk, "grappelli", "category", query_string))
        self.assertEqual(response.status_code, 200)
        self.assertJSONEqual(response.content.decode('utf-8'), [{"value": str(other.pk), "label": "?", "safe": False}])
        response = self.client.get("%s?object_id=%s&app_label=%s&model_name=%s&query_string=%s" % (reverse("grp_m2m_lookup"), category.pk, "grappelli", "category", query_string))
        self.assertEqual(response.status_code, 200)
        self.assertJSONEqual(response.content.decode('utf-8'), [{"value": str(category.pk), "label": "Category No 4 (%s)" % category.pk, "safe": False}])

        # autocomplete lookup
        response = self.client.get("%s?term=Category&app_label=%s&model_name=%s&query_string=%s" % (reverse("grp_autocomplete_lookup"), "grappelli", "category", query_string))
        self.assertEqual(response.status_code, 200)
        labels = [item["label"] for item in json.loads(response.content.decode("utf-8"))]
        self.assertEqual(len(labels), 10)
        self.assertTrue(all(label.startswith("Category No 4") for label in labels))

    def test_lookup_allowed_without_request(self):
        """
        Test that a ModelAdmin overriding lookup_allowed() without the request
        argument (deprecated, but still supported by Django 5.x) works
        """
        from grappelli.tests.admin import CategoryOptions

        def lookup_allowed(self, lookup, value):
            return super(CategoryOptions, self).lookup_allowed(lookup, value)

        category = self.get_category(0)
        self.client.login(username="Superuser001", password="superuser001")
        with mock.patch.object(CategoryOptions, "lookup_allowed", lookup_allowed, create=True):
            response = self.client.get("%s?object_id=%s&app_label=%s&model_name=%s&query_string=name__icontains=99" % (reverse("grp_related_lookup"), category.pk, "grappelli", "category"))
        self.assertEqual(response.status_code, 200)
        self.assertJSONEqual(response.content.decode('utf-8'), [{"value": str(category.pk), "label": "?", "safe": False}])

    def test_lookup_m2m_limit_choices_to_form_encoded(self):
        """
        Test that limit_choices_to with spaces is applied when query_string is
        sent form-encoded by jQuery (related/m2m lookup), i.e. with a literal "+"
        """
        self.client.login(username="Superuser001", password="superuser001")
        other, category = self.get_category(0), self.get_category(4)
        params = {"object_id": "%s,%s" % (other.pk, category.pk), "app_label": "grappelli", "model_name": "category", "query_string": "name__startswith=Category+No+4"}
        response = self.client.get(reverse("grp_m2m_lookup"), params)
        self.assertEqual(response.status_code, 200)
        self.assertJSONEqual(response.content.decode('utf-8'), [{"value": str(other.pk), "label": "?", "safe": False}, {"value": str(category.pk), "label": "Category No 4 (%s)" % category.pk, "safe": False}])

    def test_lookup_hidden_fk_limit_choices_to(self):
        """
        Test that limit_choices_to of a foreign key without related accessor
        (related_name="+") is applied with query_string
        """
        self.client.login(username="Superuser001", password="superuser001")
        query_string = "name__startswith=Category+No+7"
        other = self.get_category(0)
        response = self.client.get("%s?object_id=%s&app_label=%s&model_name=%s&query_string=%s" % (reverse("grp_related_lookup"), other.pk, "grappelli", "category", query_string))
        self.assertEqual(response.status_code, 200)
        self.assertJSONEqual(response.content.decode('utf-8'), [{"value": str(other.pk), "label": "?", "safe": False}])
        response = self.client.get("%s?term=Category&app_label=%s&model_name=%s&query_string=%s" % (reverse("grp_autocomplete_lookup"), "grappelli", "category", query_string))
        self.assertEqual(response.status_code, 200)
        labels = [item["label"] for item in json.loads(response.content.decode("utf-8"))]
        self.assertTrue(labels and all(label.startswith("Category No 7") for label in labels), labels)

    def test_lookup_m2m_limit_choices_to_spanning_relations(self):
        """
        Test that limit_choices_to of a m2m field spanning relations is applied
        with query_string (like with foreign keys)
        """
        self.client.login(username="Superuser001", password="superuser001")
        category, other = self.get_category(3), self.get_category(0)
        Entry.objects.create(title="Entry Category", date=timezone.now(), user=self.superuser_1, category=category)

        def m2m_lookup(object_id, query_string):
            response = self.client.get(reverse("grp_m2m_lookup"), {"object_id": object_id, "app_label": "grappelli", "model_name": "category", "query_string": query_string})
            self.assertEqual(response.status_code, 200)
            return json.loads(response.content.decode("utf-8"))

        rel = Entry._meta.get_field("tags").remote_field
        with mock.patch.object(rel, "limit_choices_to", {"entries__user__username": "Superuser001"}):
            query_string = "entries__user__username=Superuser001"
            self.assertEqual(m2m_lookup(other.pk, query_string)[0]["label"], "?")
            self.assertEqual(m2m_lookup(category.pk, query_string)[0]["label"], "Category No 3 (%s)" % category.pk)
            # another value is still ignored
            self.assertEqual(m2m_lookup(other.pk, "entries__user__username=xxx")[0]["label"], "Category No 0 (%s)" % other.pk)

    def test_lookup_malformed_query_string(self):
        """
        Test that query_string items without "=" (or with two) are ignored
        """
        self.client.login(username="Superuser001", password="superuser001")
        response = self.client.get(reverse("grp_autocomplete_lookup"), {"term": "Category", "app_label": "grappelli", "model_name": "category", "query_string": "foo:bar=1=2"})
        self.assertEqual(response.status_code, 200)
        self.assertEqual(len(json.loads(response.content.decode("utf-8"))), 10)

    def test_autocomplete_lookup_annotated_admin_queryset(self):
        """
        Test autocomplete with aggregate annotations in ModelAdmin.get_queryset()
        (annotate() + distinct(fields) is not implemented on PostgreSQL)
        """
        from grappelli.tests.admin import CategoryOptions

        def get_queryset(self, request):
            return super(CategoryOptions, self).get_queryset(request).annotate(entry_count=Count("entries"))

        self.client.login(username="Superuser001", password="superuser001")
        with mock.patch.object(CategoryOptions, "get_queryset", get_queryset, create=True):
            response = self.client.get(reverse("grp_autocomplete_lookup"), {"term": "Category", "app_label": "grappelli", "model_name": "category"})
        self.assertEqual(response.status_code, 200)
        self.assertEqual(len(json.loads(response.content.decode("utf-8"))), 10)
