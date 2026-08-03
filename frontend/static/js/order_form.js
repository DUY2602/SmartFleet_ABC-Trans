document.addEventListener("DOMContentLoaded", () => {
  const serviceSelect = document.querySelector("#service_type");
  const clarificationHelp = document.querySelector("#service-help");

  const updateClarificationHelp = () => {
    if (serviceSelect && clarificationHelp) {
      clarificationHelp.hidden = serviceSelect.value !== "";
    }
  };

  if (serviceSelect) {
    serviceSelect.addEventListener("change", updateClarificationHelp);
    updateClarificationHelp();
  }

  document.querySelectorAll(".js-protected-form").forEach((form) => {
    form.addEventListener("submit", () => {
      form.querySelectorAll("button[type='submit']").forEach((button) => {
        button.disabled = true;
        button.setAttribute("aria-disabled", "true");
      });
    });
  });

  const previewEls = {
    pickup: document.getElementById("preview-pickup-value"),
    dropoff: document.getElementById("preview-dropoff-value"),
    goods: document.getElementById("preview-goods"),
    weight: document.getElementById("preview-weight"),
    volume: document.getElementById("preview-volume"),
  };

  const formEls = {
    pickup: document.getElementById("pickup_location"),
    dropoff: document.getElementById("dropoff_location"),
    goods: document.getElementById("goods_type"),
    weight: document.getElementById("weight_kg"),
    volume: document.getElementById("volume_m3"),
  };

  const updatePreview = () => {
    if (previewEls.pickup)
      previewEls.pickup.textContent =
        formEls.pickup?.value?.trim() || "Not specified";
    if (previewEls.dropoff)
      previewEls.dropoff.textContent =
        formEls.dropoff?.value?.trim() || "Not specified";
    if (previewEls.goods && formEls.goods) {
      const sel = formEls.goods;
      previewEls.goods.textContent =
        sel.options[sel.selectedIndex]?.text || "—";
    }
    if (previewEls.weight) {
      const v = formEls.weight?.value;
      previewEls.weight.textContent = v ? `${parseFloat(v).toFixed(3)} kg` : "—";
    }
    if (previewEls.volume) {
      const v = formEls.volume?.value;
      previewEls.volume.textContent = v ? `${parseFloat(v).toFixed(3)} m³` : "—";
    }
  };

  Object.values(formEls).forEach((el) => {
    if (el) {
      el.addEventListener("input", updatePreview);
      el.addEventListener("change", updatePreview);
    }
  });

  const clearSavedCoordinatesWhenAddressChanges = (field, coordinateIds) => {
    if (!field || !field.dataset.initialValue) return;
    field.addEventListener("input", () => {
      if (field.value === field.dataset.initialValue) return;
      coordinateIds.forEach((id) => {
        const coordinate = document.getElementById(id);
        if (coordinate) coordinate.value = "";
      });
    });
  };
  clearSavedCoordinatesWhenAddressChanges(formEls.pickup, [
    "pickup_latitude",
    "pickup_longitude",
  ]);
  clearSavedCoordinatesWhenAddressChanges(formEls.dropoff, [
    "dropoff_latitude",
    "dropoff_longitude",
  ]);
  updatePreview();
});

(function () {
  var pickupInput = document.getElementById("pickup_location");
  var dropoffInput = document.getElementById("dropoff_location");
  var routeMapEl = document.getElementById("route-map");
  var routeInfoEl = document.getElementById("route-info");
  var distEl = document.getElementById("route-distance");
  var durEl = document.getElementById("route-duration");

  if (!pickupInput || !dropoffInput) return;

  var map = null;
  if (routeMapEl && typeof L !== "undefined") {
    map = L.map(routeMapEl, { zoomControl: false }).setView(
      [10.8231, 106.6297], 13,
    );
    L.tileLayer("https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png", {
      attribution: '&copy; <a href="https://www.openstreetmap.org/copyright">OSM</a>',
      maxZoom: 19,
    }).addTo(map);
    setTimeout(function () { map.invalidateSize(); }, 400);
  } else if (routeMapEl) {
    if (routeInfoEl) routeInfoEl.classList.remove("hidden");
    if (distEl) distEl.textContent = "Map library failed to load";
  }

  var routeLayer = null;
  var markers = [];
  var routeTimer = null;
  var orderForm = pickupInput.closest("form");
  var suggestUrl = orderForm ? orderForm.dataset.addressSuggestUrl || "" : "";
  var resolveUrl = orderForm ? orderForm.dataset.addressResolveUrl || "" : "";
  var pickupLatitude = document.getElementById("pickup_latitude");
  var pickupLongitude = document.getElementById("pickup_longitude");
  var dropoffLatitude = document.getElementById("dropoff_latitude");
  var dropoffLongitude = document.getElementById("dropoff_longitude");

  function storeRouteCoordinates(pickup, dropoff) {
    if (!pickupLatitude || !pickupLongitude || !dropoffLatitude || !dropoffLongitude) return;
    pickupLatitude.value = Number(pickup.lat).toFixed(6);
    pickupLongitude.value = Number(pickup.lon).toFixed(6);
    dropoffLatitude.value = Number(dropoff.lat).toFixed(6);
    dropoffLongitude.value = Number(dropoff.lon).toFixed(6);
  }

  function clearAddressCoordinates(input) {
    if (input === pickupInput) {
      if (pickupLatitude) pickupLatitude.value = "";
      if (pickupLongitude) pickupLongitude.value = "";
    } else if (input === dropoffInput) {
      if (dropoffLatitude) dropoffLatitude.value = "";
      if (dropoffLongitude) dropoffLongitude.value = "";
    }
    delete input.dataset.latitude;
    delete input.dataset.longitude;
  }

  var markerIcon = function (label, bg) {
    return L.divIcon({
      html: '<div style="background:' + bg + ';color:white;width:26px;height:26px;border-radius:50%;display:flex;align-items:center;justify-content:center;font-size:12px;font-weight:700;border:2px solid white;box-shadow:0 2px 8px rgba(0,0,0,.35)">' + label + '</div>',
      className: "",
      iconSize: [26, 26],
      iconAnchor: [13, 13],
    });
  };

  function scheduleRoute() {
    clearTimeout(routeTimer);
    routeTimer = setTimeout(fetchRoute, 1200);
  }

  async function fetchRoute() {
    var pickup = pickupInput.value.trim();
    var dropoff = dropoffInput.value.trim();
    if (!pickup || !dropoff) return;

    try {
      var a = await geocode(pickup, pickupInput);
      var b = await geocode(dropoff, dropoffInput);
      if (!a || !b) {
        showInfo("Could not find coordinates for the addresses", "", true);
        return;
      }
      storeRouteCoordinates(a, b);

      if (!map) return;

      var osrmUrl =
        "https://router.project-osrm.org/route/v1/driving/" +
        a.lon + "," + a.lat + ";" + b.lon + "," + b.lat +
        "?overview=full&geometries=geojson";

      var res = await fetch(osrmUrl);
      var data = await res.json();
      if (data.code !== "Ok" || !data.routes?.[0]) {
        showInfo("Route not found between these addresses", "", true);
        return;
      }

      if (routeLayer) map.removeLayer(routeLayer);
      markers.forEach(function (m) { map.removeLayer(m); });
      markers = [];

      var route = data.routes[0];

      routeLayer = L.geoJSON(route.geometry, {
        style: { color: "#4338CA", weight: 5, opacity: 0.85 },
      }).addTo(map);

      var pm = L.marker([a.lat, a.lon], {
        icon: markerIcon("A", "#059669"),
      }).addTo(map);
      var dm = L.marker([b.lat, b.lon], {
        icon: markerIcon("B", "#DC2626"),
      }).addTo(map);
      markers = [pm, dm];

      var bounds = routeLayer.getBounds().extend(pm.getLatLng()).extend(dm.getLatLng());
      map.fitBounds(bounds, { padding: [50, 50], maxZoom: 15 });

      var distKm = (route.distance / 1000).toFixed(1);
      var durMin = Math.round(distKm * 3);
      showInfo(distKm + " km", durMin + " min", false);
    } catch (e) {
      showInfo("Route preview is temporarily unavailable", "", true);
    }
  }

  function showInfo(distance, duration, isError) {
    if (!routeInfoEl) return;
    routeInfoEl.classList.remove("hidden");
    if (distEl) {
      distEl.textContent = distance;
      distEl.style.color = isError ? "#dc2626" : "";
    }
    if (durEl) {
      durEl.textContent = duration;
      durEl.style.color = isError ? "#dc2626" : "";
    }
  }

  async function geocode(address, inputEl) {
    if (inputEl && inputEl.dataset.latitude && inputEl.dataset.longitude) {
      return {
        lat: parseFloat(inputEl.dataset.latitude),
        lon: parseFloat(inputEl.dataset.longitude),
      };
    }
    return osmGeocode(address);
  }

  async function osmGeocode(address) {
    var url =
      "https://nominatim.openstreetmap.org/search?format=json&q=" +
      encodeURIComponent(address) +
      "&countrycodes=vn&limit=5&addressdetails=1&dedupe=1&accept-language=vi";
    try {
      var res = await fetch(url);
      var data = await res.json();
      if (data.length) {
        return { lat: parseFloat(data[0].lat), lon: parseFloat(data[0].lon) };
      }
      url =
        "https://nominatim.openstreetmap.org/search?format=json&q=" +
        encodeURIComponent(address) +
        "&limit=5&addressdetails=1&dedupe=1&accept-language=vi";
      res = await fetch(url);
      data = await res.json();
      if (data.length) {
        return { lat: parseFloat(data[0].lat), lon: parseFloat(data[0].lon) };
      }
    } catch (e) {}
    return null;
  }

  /* ---- Full-address autocomplete with server-side provider proxy ---- */
  function setupAutocomplete(input, dropdownId, onPick) {
    var dropdown = document.getElementById(dropdownId);
    if (!dropdown) return;
    var timer = null;
    var requestSequence = 0;
    var activeIndex = -1;

    function hide() {
      dropdown.classList.remove("show");
      input.setAttribute("aria-expanded", "false");
      input.removeAttribute("aria-activedescendant");
      activeIndex = -1;
    }

    function localityLabel(address) {
      if (!address || typeof address !== "object") return "";
      return [
        address.suburb || address.quarter || address.neighbourhood,
        address.city_district || address.district,
        address.city || address.town || address.municipality,
        address.state,
        address.postcode,
        address.country,
      ].filter(Boolean).join(", ");
    }

    function primaryLabel(result) {
      var address = result.address || {};
      var road = address.road || address.pedestrian || address.residential;
      return [address.house_number, road].filter(Boolean).join(" ") ||
        result.name || result.display_name;
    }

    function setActive(nextIndex) {
      var options = Array.from(dropdown.querySelectorAll(".ac-item"));
      if (!options.length) return;
      activeIndex = (nextIndex + options.length) % options.length;
      options.forEach(function (option, index) {
        option.classList.toggle("is-active", index === activeIndex);
        option.setAttribute("aria-selected", index === activeIndex ? "true" : "false");
      });
      input.setAttribute("aria-activedescendant", options[activeIndex].id);
      options[activeIndex].scrollIntoView({ block: "nearest" });
    }

    function commitLocation(label, latitude, longitude) {
      input.value = label;
      delete input.dataset.placeId;
      if (
        latitude !== "" && longitude !== "" &&
        Number.isFinite(Number(latitude)) && Number.isFinite(Number(longitude))
      ) {
        input.dataset.latitude = latitude;
        input.dataset.longitude = longitude;
      }
      input.dispatchEvent(new Event("change", { bubbles: true }));
      hide();
      if (onPick) onPick();
    }

    async function resolveProviderSuggestion(item) {
      input.setAttribute("aria-busy", "true");
      try {
        var url = resolveUrl + "?place_id=" + encodeURIComponent(item.place_id) +
          "&fallback=" + encodeURIComponent(item.label);
        var response = await fetch(url, { headers: { Accept: "application/json" } });
        if (!response.ok) throw new Error("resolve_failed");
        var payload = await response.json();
        var location = payload && payload.location;
        if (!location || !location.address) throw new Error("invalid_location");
        commitLocation(location.address, location.latitude, location.longitude);
      } catch (error) {
        var fallback = await osmGeocode(item.label);
        commitLocation(
          item.label,
          fallback ? fallback.lat : "",
          fallback ? fallback.lon : "",
        );
      } finally {
        input.removeAttribute("aria-busy");
      }
    }

    function renderSuggestions(items) {
      dropdown.innerHTML = "";
      if (!items.length) {
        hide();
        return;
      }
      items.forEach(function (item, index) {
        var button = document.createElement("button");
        button.type = "button";
        button.className = "ac-item";
        button.id = dropdownId + "-option-" + index;
        button.setAttribute("role", "option");
        button.setAttribute("aria-selected", "false");
        var primary = document.createElement("strong");
        primary.textContent = item.primary_text || item.label;
        button.appendChild(primary);
        if (item.secondary_text && item.secondary_text !== item.primary_text) {
          var secondary = document.createElement("small");
          secondary.textContent = item.secondary_text;
          button.appendChild(secondary);
        }
        button.addEventListener("pointerdown", function (event) {
          event.preventDefault();
        });
        button.addEventListener("click", function () {
          if (item.place_id && resolveUrl) {
            resolveProviderSuggestion(item);
          } else {
            commitLocation(item.label, item.latitude, item.longitude);
          }
        });
        dropdown.appendChild(button);
      });
      activeIndex = -1;
      dropdown.classList.add("show");
      input.setAttribute("aria-expanded", "true");
    }

    async function providerSuggestions(q) {
      if (!suggestUrl) return null;
      var response = await fetch(suggestUrl + "?q=" + encodeURIComponent(q), {
        headers: { Accept: "application/json" },
      });
      if (!response.ok) return null;
      var payload = await response.json();
      if (payload.fallback) return null;
      return Array.isArray(payload.suggestions) ? payload.suggestions : null;
    }

    async function osmSuggestions(q) {
      var url = "https://nominatim.openstreetmap.org/search?format=json&q=" +
        encodeURIComponent(q) +
        "&countrycodes=vn&limit=6&addressdetails=1&dedupe=1&accept-language=vi";
      var response = await fetch(url);
      if (!response.ok) return [];
      var data = await response.json();
      if (!Array.isArray(data)) return [];
      return data.map(function (result) {
        return {
          label: result.display_name,
          primary_text: primaryLabel(result),
          secondary_text: localityLabel(result.address),
          latitude: result.lat,
          longitude: result.lon,
        };
      });
    }

    async function updateDropdown() {
      var q = input.value.trim();
      if (q.length < 3) { hide(); return; }
      var sequence = ++requestSequence;
      try {
        var items = await providerSuggestions(q);
        if (items === null || !items.length) items = await osmSuggestions(q);
        if (sequence === requestSequence && input.value.trim() === q) {
          renderSuggestions(items);
        }
      } catch (error) {
        if (sequence === requestSequence) hide();
      }
    }

    input.addEventListener("input", function () {
      clearTimeout(timer);
      timer = setTimeout(updateDropdown, 400);
    });

    input.addEventListener("keydown", function (event) {
      if (!dropdown.classList.contains("show")) return;
      if (event.key === "ArrowDown") {
        event.preventDefault();
        setActive(activeIndex + 1);
      } else if (event.key === "ArrowUp") {
        event.preventDefault();
        setActive(activeIndex - 1);
      } else if (event.key === "Enter" && activeIndex >= 0) {
        event.preventDefault();
        dropdown.querySelectorAll(".ac-item")[activeIndex].click();
      } else if (event.key === "Escape") {
        hide();
      }
    });

    input.addEventListener("blur", function () {
      setTimeout(hide, 180);
    });
  }

  setupAutocomplete(pickupInput, "ac-pickup", scheduleRoute);
  setupAutocomplete(dropoffInput, "ac-dropoff", scheduleRoute);

  if (pickupInput.value.trim() && dropoffInput.value.trim()) {
    scheduleRoute();
  }

  pickupInput.addEventListener("input", function () {
    delete pickupInput.dataset.placeId;
    clearAddressCoordinates(pickupInput);
    scheduleRoute();
  });
  dropoffInput.addEventListener("input", function () {
    delete dropoffInput.dataset.placeId;
    clearAddressCoordinates(dropoffInput);
    scheduleRoute();
  });
})();
