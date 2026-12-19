:tocdepth: 1

.. |grappelli| replace:: Grappelli
.. |filebrowser| replace:: FileBrowser

.. _changelog:

Changelog
=========

5.0.3 (not yet released)
------------------------

* Fixed: generic related lookups and autocompletes could clear the object id when loading a change form with related widget tools on the content type field (e.g. with ``ContentType`` registered with the admin site). Saving a form with an optional object id then removed the relation (#1095).

5.0.2 (December 14th, 2026)
---------------------------

* Security: the related, m2m and autocomplete lookup views now enforce Django admin permissions. Previously, any active staff user could read objects of any installed model, and could use the ``query_string`` and ``to_field`` parameters to filter on arbitrary fields (GHSA-3647-fpv3-v4gj). Lookups now require the model to be registered with an admin site that the user may access, and the view permission. The queryset is taken from ``ModelAdmin.get_queryset()``, ``to_field`` is validated with ``ModelAdmin.to_field_allowed()``, and ``query_string`` filters are only applied if they match the ``limit_choices_to`` of a field pointing to the model. Reported by Michał Pasternak.
* Changed: as a consequence of the security fix, related, m2m and autocomplete fields show no label and no results if the user does not have the view (or change) permission for the related model, or if the related model is not registered with an admin site (e.g. with generic relations). Please check the permissions of your staff users when upgrading. Custom ``query_string`` filters, which are not defined with ``limit_choices_to``, are ignored.
* Fixed: with ``limit_choices_to`` values containing spaces, the related and m2m lookups showed "?" instead of the label.
* Fixed: the lookup views returned a server error with a malformed ``query_string`` and, for autocompletes, with an unknown model.
* Fixed: on a filtered or searched changelist, "N total" in the paginator is a link to the unfiltered changelist again, like with Django's admin. It clears search and filters in one click, but keeps ``_popup``/``_to_field`` (and ``_facets``) in a related-lookup popup. With ``show_full_result_count = False`` there is still no such link, so the paginator keeps a single "Show all" link (#1090, #1087).

5.0.1 (October 16th, 2026)
--------------------------

* Added: dark theme, following Django's admin dark-mode toggle (auto/light/dark). No configuration is required (#1018).
* Changed: |grappelli|'s skin colours are now CSS custom properties (``--grp-*``) instead of Sass-only variables, so a dark value can be overridden in plain CSS. Overriding a ``$grp-*`` Sass variable before importing |grappelli|'s sass still works exactly as before; calling a Sass colour function (e.g. ``darken()``) on a ``$grp-*`` variable *after* the import no longer works, because it now resolves to a CSS custom property. See :ref:`Customization <customizationdarktheme>` for the override pattern that replaces it.
* Fixed: Django's inlined theme-toggle icon definitions (the three ``<symbol>`` elements ``admin/color_theme_toggle.html`` references) were laying out as an empty 300x150 box; hiding them (``svg.base-svgs { display: none }``) makes every page 130-154px shorter than it would otherwise be. Net-neutral against the previous release, since the icons themselves are new in this one.
* Fixed: the jQuery UI datepicker and autocomplete overlay frame now renders the ``#888`` |grappelli| has always declared for it, instead of jQuery UI's own ``#c5c5c5``, which was winning because the declaration used a descendant selector that never reached the widget root. This matches ``#ui-timepicker``, which has always rendered ``#888``. This is a small but real change to light-theme rendering: the datepicker overlay differs by roughly 1000 pixels against the previous release.
* Fixed: ``.grp-collapse-handler`` is now bound with a single delegated click handler instead of one direct handler per element at init time, so collapsibles injected into the page after load (e.g. inline rows fetched by AJAX) toggle without re-running ``grp_collapsible()`` on the new markup (#1060).
* Fixed: on a paginated changelist, choosing "Select all N across pages" now hides the per-page "X of Y selected" counter, leaving only "All N selected". The counter's ``hidden`` class was toggled on the inner ``<span>``, which no CSS rule matched; it is now toggled on the ``li.grp-action-counter`` like every other action-bar chip (#1080).
* Fixed: changelist pagination numbers rendered as oversized filled buttons with unreadable labels, and the current page was no longer highlighted. Django now emits paginator numbers as ``<a role="button">`` and the current page as ``<a aria-current="page">`` (previously ``<span class="this-page">``). The ``a[role="button"]`` button styling added for the password-reset link (#1073) was catching the former; it is now scoped to ``a[role="button"].button``. The current-page style is now keyed off ``a[aria-current="page"]`` as well as ``span`` (#1080).
* Fixed: on a filtered changelist, the paginator carried a reset link (``href="?"``) next to the "Show all" link, and with ``show_full_result_count = False`` both of them were labelled "Show all". Clicking the reset link dropped the filters, and ``_popup``/``_to_field`` with them in a related-lookup popup. The paginator now states the counts as plain text and keeps a single link, "Show all", which puts every row on one page with the filters intact. Clearing filters is an explicit "Clear all filters" link in the filter pulldown, built from ``cl.has_active_filters`` and ``cl.clear_all_filters_qs``, so it removes the filter parameters only and leaves the search query in place (#1087).

5.0.0 (April 29th, 2026)
------------------------

* Compatibility with Django 6.x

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
