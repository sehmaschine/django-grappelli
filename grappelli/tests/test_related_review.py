# coding: utf-8

import json
from unittest import mock

from django.contrib.auth.models import User
from django.db.models import Count
from django.test import TestCase
from django.urls import reverse
from django.utils import timezone

from grappelli.tests import admin as test_admin
from grappelli.tests.models import Category, Entry


class RelatedLookupReviewTests(TestCase):

    def setUp(self):
        self.superuser = User.objects.create_superuser("su", "su@example.com", "su")
        for i in range(10):
            Category.objects.create(name="Category No %s" % i)
        self.category = Category.objects.get(name="Category No 3")
        Entry.objects.create(title="Entry", date=timezone.now(), user=self.superuser, category=self.category)
        self.client.login(username="su", password="su")

    def m2m_lookup(self, object_id, query_string):
        response = self.client.get(reverse("grp_m2m_lookup"), {
            "object_id": object_id, "app_label": "grappelli", "model_name": "category",
            "query_string": query_string})
        self.assertEqual(response.status_code, 200)
        return json.loads(response.content.decode("utf-8"))

    def test_m2m_limit_choices_to_spanning_relations(self):
        """
        limit_choices_to of a m2m field spanning relations is applied
        (like with foreign keys)
        """
        other = Category.objects.get(name="Category No 0")
        rel = Entry._meta.get_field("tags").remote_field
        query_string = "entries__user__username=su"
        with mock.patch.object(rel, "limit_choices_to", {"entries__user__username": "su"}):
            self.assertEqual(self.m2m_lookup(other.pk, query_string)[0]["label"], "?")
            self.assertEqual(self.m2m_lookup(self.category.pk, query_string)[0]["label"], "Category No 3 (%s)" % self.category.pk)
            # another value is still ignored
            self.assertEqual(self.m2m_lookup(other.pk, "entries__user__username=xxx")[0]["label"], "Category No 0 (%s)" % other.pk)

    def test_malformed_query_string(self):
        response = self.client.get(reverse("grp_autocomplete_lookup"), {
            "term": "Category", "app_label": "grappelli", "model_name": "category",
            "query_string": "foo:bar=1=2"})
        self.assertEqual(response.status_code, 200)
        self.assertEqual(len(json.loads(response.content.decode("utf-8"))), 10)

    def test_autocomplete_with_annotated_admin_queryset(self):
        """
        ModelAdmin.get_queryset() with aggregate annotations
        (annotate() + distinct(fields) is not implemented on PostgreSQL)
        """
        model_admin = test_admin.site._registry[Category]
        get_queryset = type(model_admin).get_queryset

        def annotated_get_queryset(self, request):
            return get_queryset(self, request).annotate(entry_count=Count("entries"))

        with mock.patch.object(type(model_admin), "get_queryset", annotated_get_queryset):
            response = self.client.get(reverse("grp_autocomplete_lookup"), {
                "term": "Category", "app_label": "grappelli", "model_name": "category"})
        self.assertEqual(response.status_code, 200)
        self.assertEqual(len(json.loads(response.content.decode("utf-8"))), 10)
