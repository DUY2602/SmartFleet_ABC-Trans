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
  updatePreview();
});

(function () {
  var pickupInput = document.getElementById("pickup_location");
  var dropoffInput = document.getElementById("dropoff_location");
  var routeMapEl = document.getElementById("route-map");
  var routeInfoEl = document.getElementById("route-info");
  var distEl = document.getElementById("route-distance");
  var durEl = document.getElementById("route-duration");

  if (!pickupInput || !dropoffInput || !routeMapEl) return;

  if (typeof L === "undefined") {
    if (routeInfoEl) routeInfoEl.classList.remove("hidden");
    if (distEl) distEl.textContent = "Map library failed to load";
    return;
  }

  var map = L.map(routeMapEl, { zoomControl: false }).setView(
    [10.8231, 106.6297], 13,
  );
  L.tileLayer("https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png", {
    attribution: '&copy; <a href="https://www.openstreetmap.org/copyright">OSM</a>',
    maxZoom: 19,
  }).addTo(map);
  setTimeout(function () { map.invalidateSize(); }, 400);

  var routeLayer = null;
  var markers = [];
  var routeTimer = null;
  var gdkKey = window.GDK_KEY || "";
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
    if (gdkKey && inputEl) {
      var pid = inputEl.dataset.placeId || "";
      if (pid) {
        var gdk = await gdkResolve(pid);
        if (gdk) return gdk;
      }
    }
    return osmGeocode(address);
  }

  async function gdkResolve(placeId) {
    var url = "https://api.gogoduk.com/v1/place/resolve?id=" + encodeURIComponent(placeId);
    try {
      var res = await fetch(url, { headers: { "X-API-Key": gdkKey } });
      var data = await res.json();
      if (data && data.result) {
        return { lat: parseFloat(data.result.lat), lon: parseFloat(data.result.lon) };
      }
    } catch (e) {}
    return null;
  }

  async function osmGeocode(address) {
    var url =
      "https://nominatim.openstreetmap.org/search?format=json&q=" +
      encodeURIComponent(address) +
      "&countrycodes=vn&limit=5";
    try {
      var res = await fetch(url, {
        headers: { "User-Agent": "SmartFleet/1.0" },
      });
      var data = await res.json();
      if (data.length) {
        return { lat: parseFloat(data[0].lat), lon: parseFloat(data[0].lon) };
      }
      url =
        "https://nominatim.openstreetmap.org/search?format=json&q=" +
        encodeURIComponent(address) +
        "&limit=5";
      res = await fetch(url, {
        headers: { "User-Agent": "SmartFleet/1.0" },
      });
      data = await res.json();
      if (data.length) {
        return { lat: parseFloat(data[0].lat), lon: parseFloat(data[0].lon) };
      }
    } catch (e) {}
    return null;
  }

  /* ---- Autocomplete: GoGoDuk → Nominatim fallback ---- */
  function setupAutocomplete(input, dropdownId, onPick) {
    var dropdown = document.getElementById(dropdownId);
    if (!dropdown) return;
    var timer = null;
    var gdkKey = window.GDK_KEY || "";

    function hide() { dropdown.classList.remove("show"); }

    function updateDropdown() {
      var q = input.value.trim();
      if (q.length < 3) { hide(); return; }

      if (gdkKey) {
        gdkSuggest(q, dropdown, onPick, hide);
      } else {
        osmSuggest(q, dropdown, onPick, hide);
      }
    }

    function gdkSuggest(q, dropdown, onPick, hide) {
      var url =
        "https://api.gogoduk.com/v1/suggest?input=" +
        encodeURIComponent(q) +
        "&limit=6";
      fetch(url, { headers: { "X-API-Key": gdkKey } })
        .then(function (r) { return r.json(); })
        .then(function (data) {
          dropdown.innerHTML = "";
          var predictions = data && data.predictions;
          if (!predictions || !predictions.length) {
            osmSuggest(q, dropdown, onPick, hide);
            return;
          }
          predictions.forEach(function (p) {
            var div = document.createElement("div");
            div.className = "ac-item";
            div.textContent = p.text || p.mainText || "";
            div.addEventListener("mousedown", function (e) {
              e.preventDefault();
              input.value = div.textContent;
              input.dataset.placeId = p.placeId || "";
              hide();
              if (onPick) onPick();
            });
            dropdown.appendChild(div);
          });
          dropdown.classList.add("show");
        })
        .catch(function () {
          osmSuggest(q, dropdown, onPick, hide);
        });
    }

    function osmSuggest(q, dropdown, onPick, hide) {
      var url =
        "https://nominatim.openstreetmap.org/search?format=json&q=" +
        encodeURIComponent(q) +
        "&countrycodes=vn&limit=6";
      fetch(url, { headers: { "User-Agent": "SmartFleet/1.0" } })
        .then(function (r) { return r.json(); })
        .then(function (data) {
          dropdown.innerHTML = "";
          if (!data || !data.length) { hide(); return; }
          data.forEach(function (r) {
            var div = document.createElement("div");
            div.className = "ac-item";
            div.textContent = r.display_name;
            div.addEventListener("mousedown", function (e) {
              e.preventDefault();
              input.value = r.display_name;
              delete input.dataset.placeId;
              input.dataset.latitude = r.lat;
              input.dataset.longitude = r.lon;
              hide();
              if (onPick) onPick();
            });
            dropdown.appendChild(div);
          });
          dropdown.classList.add("show");
        })
        .catch(function () { hide(); });
    }

    input.addEventListener("input", function () {
      clearTimeout(timer);
      timer = setTimeout(updateDropdown, 400);
    });

    input.addEventListener("blur", function () {
      setTimeout(hide, 300);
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
