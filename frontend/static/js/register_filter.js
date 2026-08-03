/**
 * Instant client-side filter for the order register.
 *
 * The backend round-trip costs roughly a second, so narrowing a list that is
 * already on screen must not go back to the server. Server-side filters (status,
 * customer) still own which orders are loaded; this only hides loaded rows.
 */
(function () {
  var input = document.getElementById("register_search");
  var table = document.getElementById("register-table");
  if (!input || !table) return;

  var counter = document.getElementById("register-visible-count");
  var noMatch = document.getElementById("register-no-match");
  var rows = Array.prototype.slice.call(table.tBodies[0].rows);
  var haystacks = rows.map(function (row) {
    return row.textContent.replace(/\s+/g, " ").toLowerCase();
  });

  function apply() {
    var needle = input.value.trim().toLowerCase();
    var visible = 0;
    for (var i = 0; i < rows.length; i++) {
      var hit = !needle || haystacks[i].indexOf(needle) !== -1;
      rows[i].hidden = !hit;
      if (hit) visible++;
    }
    if (counter) counter.textContent = String(visible);
    if (noMatch) noMatch.hidden = visible !== 0;
  }

  var pending;
  input.addEventListener("input", function () {
    window.clearTimeout(pending);
    pending = window.setTimeout(apply, 120);
  });

  // The search box narrows rows that are already loaded, so submitting it would
  // only cost a round-trip that changes nothing.
  input.addEventListener("keydown", function (event) {
    if (event.key === "Enter") event.preventDefault();
  });
})();
