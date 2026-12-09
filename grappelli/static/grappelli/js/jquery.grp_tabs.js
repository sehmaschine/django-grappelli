/**
 * GRAPPELLI CHANGEFORM TABS
 * switches the tab panels rendered by admin/includes/changeform_tabs.html.
 *
 * Without JavaScript all panels are visible one below the other.
 * The selected tab is kept in the URL (#tab-<slug>) and in the action of the
 * form, so it survives "Save and continue editing". After a submit with
 * errors the first tab with errors wins over the URL.
 *
 * grappelli.showTabFor(element) selects the tab containing element (e.g. a
 * field you want to scroll to) without touching the URL. Selecting a tab
 * triggers "grp-tab-shown" (with the slug) on the tabs container.
 */

(function($) {
    var HASH_PREFIX = "#tab-";

    var _hashSlug = function() {
        var hash = window.location.hash;
        return hash.indexOf(HASH_PREFIX) === 0 ? decodeURIComponent(hash.slice(HASH_PREFIX.length)) : "";
    };

    $.fn.grp_tabs = function() {
        return this.each(function() {
            var container = $(this);
            if (container.data("grpTabsShow")) { return; }
            var nav = container.children(".grp-tabs-nav");
            var tabs = nav.find("[role=tab]");
            var panels = container.children(".grp-tab-panel");
            var form = container.closest("form");
            var slugs = tabs.map(function() { return $(this).attr("data-grp-tab"); }).get();

            var show = function(slug, options) {
                options = options || {};
                if ($.inArray(slug, slugs) === -1) { return false; }
                tabs.each(function() {
                    var tab = $(this);
                    var selected = tab.attr("data-grp-tab") === slug;
                    tab.toggleClass("grp-selected", selected)
                        .attr("aria-selected", selected ? "true" : "false")
                        .attr("tabindex", selected ? "0" : "-1");
                    if (selected && options.focus) { tab.trigger("focus"); }
                });
                panels.each(function() {
                    var panel = $(this);
                    panel.toggleClass("grp-tab-active", panel.attr("data-grp-tab-panel") === slug);
                });
                if (options.updateUrl && window.history && window.history.replaceState) {
                    window.history.replaceState(window.history.state, "", HASH_PREFIX + encodeURIComponent(slug));
                }
                if (form.length) {
                    var action = (form.attr("action") || "").split("#")[0];
                    form.attr("action", action + HASH_PREFIX + encodeURIComponent(slug));
                }
                container.trigger("grp-tab-shown", [slug]);
                return true;
            };
            container.data("grpTabsShow", show);

            tabs.on("click", function(e) {
                e.preventDefault();
                show($(this).attr("data-grp-tab"), {updateUrl: true});
            });

            // keyboard: arrows, home, end (WAI-ARIA tabs pattern)
            tabs.on("keydown", function(e) {
                var index = $.inArray($(this).attr("data-grp-tab"), slugs);
                var target = null;
                switch (e.key) {
                    case "ArrowRight": target = (index + 1) % slugs.length; break;
                    case "ArrowLeft": target = (index - 1 + slugs.length) % slugs.length; break;
                    case "Home": target = 0; break;
                    case "End": target = slugs.length - 1; break;
                }
                if (target !== null) {
                    e.preventDefault();
                    show(slugs[target], {updateUrl: true, focus: true});
                }
            });

            $(window).on("hashchange", function() {
                var slug = _hashSlug();
                if (slug) {
                    show(slug);
                } else if (window.location.hash.length > 1) {
                    // an anchor inside a hidden panel, e.g. #id_title
                    var target = document.getElementById(window.location.hash.slice(1));
                    if (target && $.contains(container[0], target)) { grappelli.showTabFor(target); }
                }
            });

            container.addClass("grp-tabs-enabled");
            // a tab with errors wins over the URL (and replaces it there)
            var hashSlug = _hashSlug();
            var errorSlug = container.attr("data-grp-tabs-active");
            show(errorSlug, {updateUrl: hashSlug !== "" && hashSlug !== errorSlug}) ||
                show(hashSlug) || show(slugs[0]);
        });
    };

    grappelli.showTabFor = function(element) {
        var shown = false;
        $(element).parents(".grp-tab-panel").each(function() {
            var show = $(this).parent("[data-grp-tabs]").data("grpTabsShow");
            // the URL is left alone: the caller may be using its own fragment
            if (show) { shown = show($(this).attr("data-grp-tab-panel")) || shown; }
        });
        return shown;
    };
})(grp.jQuery);
