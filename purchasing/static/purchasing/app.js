/* PMS Offshore — Supplier Management UI (vanilla JS, no dependencies) */
(function () {
  "use strict";

  /* ---------- Sidebar (mobile collapsible) ---------- */
  var toggle = document.getElementById("sidebarToggle");
  var sidebar = document.getElementById("appSidebar");
  var closeSidebar = document.getElementById("sidebarClose");
  if (toggle && sidebar) {
    toggle.addEventListener("click", function () {
      var open = document.body.classList.toggle("sidebar-open");
      toggle.setAttribute("aria-expanded", open ? "true" : "false");
    });
    var hideSidebar = function () {
      document.body.classList.remove("sidebar-open");
      toggle.setAttribute("aria-expanded", "false");
    };
    if (closeSidebar) closeSidebar.addEventListener("click", hideSidebar);
    sidebar.addEventListener("click", function (event) {
      if (event.target.closest("a") && window.innerWidth <= 900) hideSidebar();
    });
  }

  /* ---------- Tabs ---------- */
  document.querySelectorAll("[data-tab-target]").forEach(function (btn) {
    btn.addEventListener("click", function () {
      var target = document.querySelector(btn.getAttribute("data-tab-target"));
      if (!target) return;
      var group = btn.closest(".supplier-tabs");
      if (group) {
        group.querySelectorAll("[data-tab-target]").forEach(function (b) {
          b.classList.remove("active");
          b.setAttribute("aria-selected", "false");
        });
      }
      var scope = btn.closest("[data-tab-scope]") || document;
      scope.querySelectorAll(".tab-pane").forEach(function (pane) {
        pane.classList.remove("active");
      });
      target.classList.add("active");
      btn.classList.add("active");
      btn.setAttribute("aria-selected", "true");
    });
  });

  /* Open a tab linked from the page URL hash, e.g. #pane-activities */
  function openHashTab() {
    if (!window.location.hash) return;
    var hashBtn = document.querySelector('[data-tab-target="' + window.location.hash + '"]');
    if (hashBtn) hashBtn.click();
  }
  openHashTab();
  window.addEventListener("hashchange", openHashTab);

  /* ---------- Activities table: search / filter / sort / paginate ---------- */
  var table = document.getElementById("activitiesTable");
  if (table) {
    var tbody = table.tBodies[0];
    var allRows = Array.prototype.slice.call(tbody.rows).filter(function (row) {
      return !row.classList.contains("empty-row");
    });
    var search = document.getElementById("activitySearch");
    var filter = document.getElementById("activityFilter");
    var pager = document.getElementById("activityPager");
    var info = document.getElementById("activityInfo");
    var pageSize = 7;
    var currentPage = 1;

    function rowData(row) {
      return row.getAttribute("data-search") || "";
    }

    function filteredRows() {
      var query = search ? search.value.trim().toLowerCase() : "";
      var category = filter ? filter.value : "";
      return allRows.filter(function (row) {
        var matchesQuery = !query || rowData(row).toLowerCase().indexOf(query) !== -1;
        var matchesCategory = !category || row.getAttribute("data-category") === category;
        return matchesQuery && matchesCategory;
      });
    }

    function render() {
      var rows = filteredRows();
      var pages = Math.max(1, Math.ceil(rows.length / pageSize));
      if (currentPage > pages) currentPage = pages;
      allRows.forEach(function (row) { row.style.display = "none"; });
      rows.slice((currentPage - 1) * pageSize, currentPage * pageSize).forEach(function (row) {
        row.style.display = "";
      });
      if (info) {
        if (!rows.length) {
          info.textContent = "";
        } else {
          var start = (currentPage - 1) * pageSize + 1;
          var end = Math.min(currentPage * pageSize, rows.length);
          info.textContent = start + "–" + end + " / " + rows.length;
        }
      }
      if (pager) {
        pager.innerHTML = "";
        if (pages > 1) {
          var prevLabel = pager.getAttribute("data-prev") || "‹";
          var nextLabel = pager.getAttribute("data-next") || "›";

          function addButton(label, pageNumber, disabled, extraClass) {
            var pageBtn = document.createElement("button");
            pageBtn.type = "button";
            pageBtn.className = "page-btn" + (extraClass ? " " + extraClass : "");
            pageBtn.textContent = label;
            if (disabled) {
              pageBtn.disabled = true;
            } else {
              pageBtn.addEventListener("click", function () {
                currentPage = pageNumber;
                render();
              });
            }
            pager.appendChild(pageBtn);
          }

          addButton(prevLabel, currentPage - 1, currentPage === 1, "nav-btn");

          var pageSet = [];
          if (pages <= 7) {
            for (var p = 1; p <= pages; p++) pageSet.push(p);
          } else {
            pageSet.push(1);
            var start = Math.max(2, currentPage - 1);
            var end = Math.min(pages - 1, currentPage + 1);
            if (start > 2) pageSet.push("…");
            for (var q = start; q <= end; q++) pageSet.push(q);
            if (end < pages - 1) pageSet.push("…");
            pageSet.push(pages);
          }

          pageSet.forEach(function (item) {
            if (item === "…") {
              var gap = document.createElement("span");
              gap.className = "page-ellipsis";
              gap.textContent = "…";
              pager.appendChild(gap);
              return;
            }
            addButton(String(item), item, false, item === currentPage ? "active" : "");
          });

          addButton(nextLabel, currentPage + 1, currentPage === pages, "nav-btn");
        }
      }
      var empty = document.getElementById("activitiesEmpty");
      if (empty) empty.style.display = rows.length ? "none" : "";
    }

    if (search) {
      search.addEventListener("input", function () { currentPage = 1; render(); });
    }
    if (filter) {
      if (filter.getAttribute("data-from-rows") === "true") {
        var seen = {};
        allRows.forEach(function (row) {
          var category = row.getAttribute("data-category");
          if (category && !seen[category]) {
            seen[category] = true;
            var option = document.createElement("option");
            option.value = category;
            option.textContent = category;
            filter.appendChild(option);
          }
        });
      }
      filter.addEventListener("change", function () { currentPage = 1; render(); });
    }

    table.querySelectorAll("th[data-sort]").forEach(function (th) {
      th.style.cursor = "pointer";
      th.addEventListener("click", function () {
        var key = th.getAttribute("data-sort");
        var direction = th.getAttribute("data-direction") === "asc" ? "desc" : "asc";
        table.querySelectorAll("th[data-sort]").forEach(function (other) {
          other.removeAttribute("data-direction");
        });
        th.setAttribute("data-direction", direction);
        allRows.sort(function (a, b) {
          var va = (a.getAttribute("data-" + key) || "").toLowerCase();
          var vb = (b.getAttribute("data-" + key) || "").toLowerCase();
          return va > vb ? 1 : va < vb ? -1 : 0;
        });
        if (direction === "desc") allRows.reverse();
        allRows.forEach(function (row) { tbody.appendChild(row); });
        render();
      });
    });

    render();
  }
})();
