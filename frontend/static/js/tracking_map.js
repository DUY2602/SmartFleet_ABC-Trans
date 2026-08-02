(function () {
  "use strict";

  var routeMap = null;
  var deviceMarker = null;

  function readRoutePoints() {
    var dataNode = document.getElementById("tracking-route-data");
    if (!dataNode) return [];
    try {
      var points = JSON.parse(dataNode.textContent || "[]");
      return Array.isArray(points) ? points : [];
    } catch (_error) {
      return [];
    }
  }

  function showFallback(message) {
    var shell = document.getElementById("tracking-map-shell");
    var note = document.querySelector(".sf-map-fallback-note p");
    if (shell) shell.classList.remove("is-map-ready");
    if (note && message) note.textContent = message;
  }

  function initialiseRouteMap() {
    var mapNode = document.getElementById("tracking-map");
    var shell = document.getElementById("tracking-map-shell");
    var points = readRoutePoints();
    if (!mapNode || !shell || !points.length || typeof window.L === "undefined") return;

    var coordinates = points.map(function (point) {
      return [Number(point.latitude), Number(point.longitude)];
    });
    if (coordinates.some(function (point) { return !Number.isFinite(point[0]) || !Number.isFinite(point[1]); })) return;

    routeMap = window.L.map(mapNode, { zoomControl: true, scrollWheelZoom: false });
    var tileFailures = 0;
    var tiles = window.L.tileLayer("https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png", {
      maxZoom: 19,
      attribution: '&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a> contributors'
    });
    tiles.on("tileerror", function () {
      tileFailures += 1;
      if (tileFailures >= 4) showFallback("Map tiles could not load. The recorded route remains available as a coordinate plot.");
    });
    tiles.addTo(routeMap);

    if (coordinates.length > 1) {
      window.L.polyline(coordinates, { color: "#2563eb", weight: 5, opacity: 0.9, lineCap: "round" }).addTo(routeMap);
    }

    coordinates.forEach(function (coordinate, index) {
      var isStart = index === 0;
      var isLatest = index === coordinates.length - 1;
      var color = isLatest ? "#2563eb" : (isStart ? "#15803d" : "#ffffff");
      var marker = window.L.circleMarker(coordinate, {
        radius: isStart || isLatest ? 8 : 5,
        color: isLatest ? "#ffffff" : "#2563eb",
        weight: 3,
        fillColor: color,
        fillOpacity: 1
      }).addTo(routeMap);
      var label = isStart && isLatest ? "Current position" : (isStart ? "Route start" : (isLatest ? "Latest position" : "GPS point " + (index + 1)));
      marker.bindTooltip(label, { direction: "top", offset: [0, -7] });
    });

    if (coordinates.length === 1) routeMap.setView(coordinates[0], 15);
    else routeMap.fitBounds(coordinates, { padding: [42, 42], maxZoom: 16 });
    shell.classList.add("is-map-ready");
  }

  function locationErrorMessage(error) {
    if (!error) return "Location could not be read. Enter the coordinates manually.";
    if (error.code === 1) return "Location permission was denied. Allow location access in your browser or enter the coordinates manually.";
    if (error.code === 2) return "This device could not determine its position. Move to an area with better signal or enter coordinates manually.";
    if (error.code === 3) return "The GPS request timed out. Try again or enter the coordinates manually.";
    return "Location could not be read. Enter the coordinates manually.";
  }

  function initialiseGpsCapture() {
    var button = document.getElementById("capture-device-location");
    var latitude = document.getElementById("gps-latitude");
    var longitude = document.getElementById("gps-longitude");
    var status = document.getElementById("gps-capture-status");
    var manual = document.querySelector(".sf-manual-coordinates");
    if (!button || !latitude || !longitude || !status) return;

    button.addEventListener("click", function () {
      if (!navigator.geolocation) {
        status.textContent = "This browser does not provide device location. Enter the coordinates manually.";
        status.className = "sf-location-status is-error";
        if (manual) manual.open = true;
        return;
      }

      button.disabled = true;
      button.setAttribute("aria-busy", "true");
      button.classList.add("is-loading");
      status.textContent = "Locating this device…";
      status.className = "sf-location-status is-loading";

      navigator.geolocation.getCurrentPosition(function (position) {
        var lat = position.coords.latitude;
        var lng = position.coords.longitude;
        latitude.value = lat.toFixed(6);
        longitude.value = lng.toFixed(6);
        status.textContent = "Location ready (accuracy approximately " + Math.round(position.coords.accuracy) + " m). Review it, then save the GPS point.";
        status.className = "sf-location-status is-success";
        if (manual) manual.open = true;

        if (routeMap && typeof window.L !== "undefined") {
          if (deviceMarker) routeMap.removeLayer(deviceMarker);
          deviceMarker = window.L.circleMarker([lat, lng], {
            radius: 9,
            color: "#ffffff",
            weight: 3,
            fillColor: "#f59e0b",
            fillOpacity: 1
          }).addTo(routeMap).bindTooltip("Unsaved device position", { direction: "top" }).openTooltip();
          routeMap.setView([lat, lng], Math.max(routeMap.getZoom(), 15));
        }
        button.disabled = false;
        button.removeAttribute("aria-busy");
        button.classList.remove("is-loading");
      }, function (error) {
        status.textContent = locationErrorMessage(error);
        status.className = "sf-location-status is-error";
        if (manual) manual.open = true;
        button.disabled = false;
        button.removeAttribute("aria-busy");
        button.classList.remove("is-loading");
      }, {
        enableHighAccuracy: true,
        timeout: 12000,
        maximumAge: 15000
      });
    });
  }

  document.addEventListener("DOMContentLoaded", function () {
    initialiseRouteMap();
    initialiseGpsCapture();
  });
})();
