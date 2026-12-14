:tocdepth: 1

.. |grappelli| replace:: Grappelli
.. |filebrowser| replace:: FileBrowser

.. _changelog:

Changelog
=========

4.0.7 (not yet released)
------------------------

4.0.6 (December 14th, 2026)
---------------------------

* Security: the related, m2m and autocomplete lookup views now enforce Django admin permissions. Previously, any active staff user could read objects of any installed model, and could use the ``query_string`` and ``to_field`` parameters to filter on arbitrary fields (GHSA-3647-fpv3-v4gj). Lookups now require the model to be registered with an admin site that the user may access, and the view permission. The queryset is taken from ``ModelAdmin.get_queryset()``, ``to_field`` is validated with ``ModelAdmin.to_field_allowed()``, and ``query_string`` filters are only applied if they match the ``limit_choices_to`` of a field pointing to the model. Reported by Michał Pasternak.
* Changed: as a consequence of the security fix, related, m2m and autocomplete fields show no label and no results if the user does not have the view (or change) permission for the related model, or if the related model is not registered with an admin site (e.g. with generic relations). Please check the permissions of your staff users when upgrading. Custom ``query_string`` filters, which are not defined with ``limit_choices_to``, are ignored.
* Fixed: with ``limit_choices_to`` values containing spaces, the related and m2m lookups showed "?" instead of the label.
* Fixed: the lookup views returned a server error with a malformed ``query_string`` and, for autocompletes, with an unknown model.
* Fixed: links with ``role="button"`` are now styled as buttons (#1073).

4.0.5 (December 14th, 2026)
---------------------------

* This release was built from the wrong commit and has been yanked from PyPI. It does **not** contain the security fix and the other changes listed for 4.0.6. Please use 4.0.6 instead.

4.0.4 (April 28th, 2026)
------------------------

* Improved: raised margins within radiolists
* Improved: layout for multiple inputs in related widget
* Improved: layout for related widget display in change list

4.0.3 (November 27th 2025)
--------------------------

* Fixed: Button styles for choose, remove and reset permissions (#1069)
* Fixed: Removed "font-weight: bold" style for "a" selector (#1070, #1071)

4.0.2 (April 28th 2025)
-----------------------

* Improved: Minor layout correction for ui-datepicker-titles.
* Fixed: ChangeList filter template (#1066)
* Fixed: Dynamic grappelli dashboard size based on `columns` from Dashboard class (#808, #853)
* Fixed: Integration of ui-datepicker prev/next icons (#1057).
* Fixed: Selections with TextField and Collapsibles (#1063, #1064).
* Fixed: Submit row in change/add view partially hides datepicker (#1062).
* Fixed translation string (#1055).

4.0.1 (April 25th 2024)
-----------------------

* Compatibility with Django 5.x

3.0.9 (April 25th 2024)
-----------------------

* Adjusted checkbox (and related radio) styles.
* Added block submit-row to allow extending the submit line.
* Removed `length_is` template filter in favour of `length`.
* Fixed: breadcrumbs block.
* Fixed: logout link (POST instead of GET).
* Fixed: First non-checkbox column in changelist aligned center.
* Fixed: Delete a warning with Python 3.12.
* Fixed: Translation string of Cancel button with Form.
* Fixed: Trigger change event in dismissRelatedLookupPopup.

3.0.8 (September 21st 2023)
---------------------------

* Fixed collectstatic with ManifestStaticFilesStorage.
* Fixed removing text with DateTime Shortcuts.
* Fixed autocomplete inlines with new rows.
* Improved CSS (removed compass).

3.0.7 (August 15th 2023)
------------------------

* Updated jQueryUI to 1.13.2.
* Added readthedocs yaml file.

3.0.6 (May 3rd 2023)
--------------------

* Fixed incorrect label of option returned by RelatedLookup view.

3.0.5 (March 20th 2023)
-----------------------

* Removed package.json from jquery-ui.
* Fixed change_list_filter_confirm peoduces wrong url parameters.
* Fixed change_list_filter_confirm is using admin_list.admin_list_filter instead of grp_tags.admin_list_filter.
* Added default for dummy template with dahboard (because of django-compressor offline compression).

3.0.4 (November 22nd 2022)
--------------------------

* Fixed race condition issue with Grunt.
* Fixed readonly ID field.

3.0.3 (February 18th 2022)
--------------------------

* Fixed utf-8 characters in TinyMCE staticfiles.

3.0.2 (January 21st 2022)
-------------------------

* Fixed changelist actions.

3.0.1 (January 12th 2022)
-------------------------

* First release of Grappelli which is compatible with Django 4.0.
