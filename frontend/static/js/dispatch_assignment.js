(function () {
  "use strict";

  function normalise(value) {
    return String(value || "").trim().toLowerCase();
  }

  function updateSelectedCards() {
    document.querySelectorAll(".sf-ranked-resource-card, .sf-fleet-result").forEach(function (card) {
      var input = card.querySelector('input[type="radio"]');
      card.classList.toggle("is-selected", Boolean(input && input.checked));
    });

    var selectedVehicle = document.querySelector('input[name="vehicle_id"]:checked');
    var driverSelect = document.getElementById("driver_id");
    var vehicleSummary = document.getElementById("assignment-vehicle-summary");
    var driverSummary = document.getElementById("assignment-driver-summary");
    if (vehicleSummary && selectedVehicle) {
      vehicleSummary.textContent = selectedVehicle.dataset.resourceLabel || "Selected vehicle";
    }
    if (driverSummary && driverSelect && driverSelect.selectedOptions.length) {
      driverSummary.textContent = driverSelect.selectedOptions[0].textContent.split("—")[0].trim();
    }
  }

  function initialiseVehicleSearch() {
    var search = document.getElementById("vehicle-search");
    var results = Array.prototype.slice.call(document.querySelectorAll("[data-vehicle-search]"));
    var count = document.getElementById("vehicle-search-count");
    var empty = document.getElementById("vehicle-search-empty");
    if (!search || !results.length) return;

    search.addEventListener("input", function () {
      var query = normalise(search.value);
      var visible = 0;
      results.forEach(function (result) {
        var matches = !query || normalise(result.dataset.vehicleSearch).indexOf(query) !== -1;
        result.hidden = !matches;
        if (matches) visible += 1;
      });
      if (count) count.textContent = visible + (visible === 1 ? " vehicle" : " vehicles");
      if (empty) empty.hidden = visible !== 0;
    });
  }

  document.addEventListener("DOMContentLoaded", function () {
    initialiseVehicleSearch();
    updateSelectedCards();
    document.querySelectorAll('input[name="vehicle_id"]').forEach(function (input) {
      input.addEventListener("change", updateSelectedCards);
    });
    var driverSelect = document.getElementById("driver_id");
    if (driverSelect) driverSelect.addEventListener("change", updateSelectedCards);
  });
})();
