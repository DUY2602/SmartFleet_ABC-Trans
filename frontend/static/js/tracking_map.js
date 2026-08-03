(function () {
  "use strict";

  var routeMap = null;
  var deviceMarker = null;
  var routeBounds = null;

  function readJsonData(id, fallback) {
    var dataNode = document.getElementById(id);
    if (!dataNode) return fallback;
    try {
      return JSON.parse(dataNode.textContent || "null") || fallback;
    } catch (_error) {
      return fallback;
    }
  }

  function readRoutePoints() {
    var points = readJsonData("tracking-route-data", []);
    return Array.isArray(points) ? points : [];
  }

  function readPlannedRoute() {
    var plan = readJsonData("tracking-plan-data", {});
    return {
      milestone: String(plan.milestone || ""),
      pickup: plan.pickup || {},
      dropoff: plan.dropoff || {}
    };
  }

  function validVietnamCoordinate(latitude, longitude) {
    return Number.isFinite(latitude) && Number.isFinite(longitude) &&
      latitude >= 8 && latitude <= 24 && longitude >= 102 && longitude <= 110;
  }

  function planCoordinates(plan) {
    var pickup = [Number(plan.pickup.latitude), Number(plan.pickup.longitude)];
    var dropoff = [Number(plan.dropoff.latitude), Number(plan.dropoff.longitude)];
    if (!validVietnamCoordinate(pickup[0], pickup[1]) || !validVietnamCoordinate(dropoff[0], dropoff[1])) return null;
    return { pickup: pickup, dropoff: dropoff };
  }

  function showFallback(message) {
    var shell = document.getElementById("tracking-map-shell");
    var note = document.querySelector(".sf-map-fallback-note p");
    if (shell) {
      shell.classList.remove("is-map-ready");
      shell.classList.add("is-map-failed");
    }
    if (note && message) note.textContent = message;
  }

  function markerIcon(kind, visibleLabel, accessibleLabel, state) {
    var size = kind === "middle" ? 13 : (kind === "gps" ? 38 : 33);
    return window.L.divIcon({
      className: "sf-route-marker-icon",
      html: '<span class="sf-route-marker is-' + kind + (state ? " " + state : "") + '">' + visibleLabel + "</span>",
      iconSize: [size, size],
      iconAnchor: [size / 2, size / 2],
      tooltipAnchor: [0, -(size / 2 + 5)],
      ariaLabel: accessibleLabel
    });
  }

  function tooltipContent(title, detail) {
    var content = document.createElement("div");
    var heading = document.createElement("strong");
    heading.textContent = title;
    content.appendChild(heading);
    if (detail) {
      var address = document.createElement("div");
      address.textContent = detail;
      content.appendChild(address);
    }
    return content;
  }

  function extendRouteBounds(coordinates) {
    if (!coordinates.length) return;
    if (!routeBounds) routeBounds = window.L.latLngBounds(coordinates);
    else coordinates.forEach(function (coordinate) { routeBounds.extend(coordinate); });
  }

  function fitRoute() {
    if (!routeMap || !routeBounds) return;
    if (routeBounds.getNorthEast().equals(routeBounds.getSouthWest())) {
      routeMap.setView(routeBounds.getCenter(), 15);
      return;
    }
    routeMap.fitBounds(routeBounds, { padding: [54, 54], maxZoom: 15 });
  }

  function addFitControl() {
    var FitControl = window.L.Control.extend({
      options: { position: "bottomright" },
      onAdd: function () {
        var button = window.L.DomUtil.create("button", "sf-map-fit-control");
        button.type = "button";
        button.title = "Fit the planned route and GPS position";
        button.setAttribute("aria-label", "Fit the planned route and GPS position");
        button.innerHTML = '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M8 3H3v5M16 3h5v5M8 21H3v-5M16 21h5v-5"/></svg>';
        window.L.DomEvent.disableClickPropagation(button);
        window.L.DomEvent.on(button, "click", fitRoute);
        return button;
      }
    });
    new FitControl().addTo(routeMap);
  }

  function distanceKilometres(first, second) {
    var radians = Math.PI / 180;
    var deltaLatitude = (second[0] - first[0]) * radians;
    var deltaLongitude = (second[1] - first[1]) * radians;
    var latitudeA = first[0] * radians;
    var latitudeB = second[0] * radians;
    var haversine = Math.sin(deltaLatitude / 2) ** 2 +
      Math.cos(latitudeA) * Math.cos(latitudeB) * Math.sin(deltaLongitude / 2) ** 2;
    return 6371 * 2 * Math.atan2(Math.sqrt(haversine), Math.sqrt(1 - haversine));
  }

  function updatePlannedDistance(message) {
    var output = document.getElementById("planned-route-distance");
    if (output) output.textContent = message;
  }

  function drawLine(coordinates, color, weight, options) {
    return window.L.polyline(coordinates, Object.assign({
      color: color,
      weight: weight,
      opacity: 0.94,
      lineCap: "round",
      lineJoin: "round"
    }, options || {})).addTo(routeMap);
  }

  async function drawPlannedRoute(plan, coordinates) {
    var milestoneClass = "is-" + String(plan.milestone || "pending").toLowerCase();
    var routeColor = plan.milestone === "DELIVERED" ? "#15803d" :
      (plan.milestone === "DELIVERY_FAILED" ? "#b45309" : "#2563eb");
    var pickupState = plan.milestone === "PICKED_UP" ? "is-current" :
      (["IN_TRANSIT", "DELIVERED"].indexOf(plan.milestone) >= 0 ? "is-complete" : "");
    var dropoffState = plan.milestone === "IN_TRANSIT" ? "is-current" :
      (plan.milestone === "DELIVERED" ? "is-complete" :
        (plan.milestone === "DELIVERY_FAILED" ? "is-failed" : ""));
    var straightLine = drawLine(
      [coordinates.pickup, coordinates.dropoff],
      routeColor,
      4,
      { dashArray: "8 9", opacity: 0.72, className: "sf-planned-route-line " + milestoneClass }
    );
    window.L.marker(coordinates.pickup, {
      icon: markerIcon("pickup", "A", "Pickup address", pickupState),
      keyboard: true,
      title: "Pickup address"
    }).addTo(routeMap).bindTooltip(
      tooltipContent("Pickup", String(plan.pickup.address || "")),
      { direction: "top", opacity: 0.98 }
    );
    window.L.marker(coordinates.dropoff, {
      icon: markerIcon("dropoff", "B", "Delivery address", dropoffState),
      keyboard: true,
      title: "Delivery address"
    }).addTo(routeMap).bindTooltip(
      tooltipContent("Delivery", String(plan.dropoff.address || "")),
      { direction: "top", opacity: 0.98 }
    );

    extendRouteBounds([coordinates.pickup, coordinates.dropoff]);
    var directDistance = distanceKilometres(coordinates.pickup, coordinates.dropoff);
    updatePlannedDistance("≈ " + directDistance.toFixed(1) + " km direct");

    var controller = typeof AbortController === "undefined" ? null : new AbortController();
    var timeoutId = controller ? window.setTimeout(function () { controller.abort(); }, 9000) : null;
    var url = "https://router.project-osrm.org/route/v1/driving/" +
      coordinates.pickup[1] + "," + coordinates.pickup[0] + ";" +
      coordinates.dropoff[1] + "," + coordinates.dropoff[0] +
      "?overview=full&geometries=geojson";

    try {
      var response = await fetch(url, controller ? { signal: controller.signal } : {});
      if (!response.ok) throw new Error("Route service returned " + response.status);
      var payload = await response.json();
      var route = payload && payload.code === "Ok" && payload.routes && payload.routes[0];
      if (!route || !route.geometry || !Array.isArray(route.geometry.coordinates)) throw new Error("Route unavailable");

      var roadCoordinates = route.geometry.coordinates.map(function (coordinate) {
        return [Number(coordinate[1]), Number(coordinate[0])];
      });
      routeMap.removeLayer(straightLine);
      drawLine(roadCoordinates, "#ffffff", 10, { opacity: 0.92, className: "sf-planned-route-casing" });
      drawLine(roadCoordinates, routeColor, 5, { className: "sf-planned-route-line " + milestoneClass });
      extendRouteBounds(roadCoordinates);

      var distance = Number(route.distance) / 1000;
      var durationMinutes = Math.round(Number(route.duration) / 60);
      var duration = durationMinutes >= 60 ?
        Math.floor(durationMinutes / 60) + "h " + (durationMinutes % 60) + "m" :
        durationMinutes + " min";
      updatePlannedDistance(distance.toFixed(1) + " km · " + duration);
      fitRoute();
    } catch (_error) {
      updatePlannedDistance("≈ " + directDistance.toFixed(1) + " km · road route unavailable");
    } finally {
      if (timeoutId) window.clearTimeout(timeoutId);
    }
  }

  function drawGpsTelemetry(points) {
    var coordinates = points.map(function (point) {
      return [Number(point.latitude), Number(point.longitude)];
    });
    if (coordinates.some(function (coordinate) {
      return !validVietnamCoordinate(coordinate[0], coordinate[1]);
    })) return [];

    if (coordinates.length > 1) {
      drawLine(coordinates, "#ffffff", 7, { opacity: 0.85 });
      drawLine(coordinates, "#c06c10", 3, { dashArray: "4 7", opacity: 0.9 });
    }
    coordinates.forEach(function (coordinate, index) {
      var isLatest = index === coordinates.length - 1;
      var kind = isLatest ? "gps" : "middle";
      var label = isLatest ? "Latest GPS" : "Saved GPS position " + (index + 1);
      window.L.marker(coordinate, {
        icon: markerIcon(kind, isLatest ? "GPS" : "", label),
        keyboard: true,
        title: label
      }).addTo(routeMap).bindTooltip(label, { direction: "top", opacity: 0.96 });
    });
    extendRouteBounds(coordinates);
    return coordinates;
  }

  function initialiseRouteMap() {
    var mapNode = document.getElementById("tracking-map");
    var shell = document.getElementById("tracking-map-shell");
    if (!mapNode || !shell) return;
    if (typeof window.L === "undefined") {
      showFallback("The map library could not load. Refresh the page to try again.");
      return;
    }

    routeMap = window.L.map(mapNode, {
      zoomControl: false,
      scrollWheelZoom: false,
      attributionControl: true
    }).setView([15.9, 106.9], 5);
    window.L.control.zoom({ position: "bottomright" }).addTo(routeMap);

    var tileFailures = 0;
    var tiles = window.L.tileLayer("https://{s}.basemaps.cartocdn.com/rastertiles/voyager/{z}/{x}/{y}{r}.png", {
      subdomains: "abcd",
      maxZoom: 19,
      attribution: '&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a> contributors &copy; <a href="https://carto.com/attributions">CARTO</a>'
    });
    tiles.once("load", function () {
      shell.classList.remove("is-map-failed");
      shell.classList.add("is-map-ready");
    });
    tiles.on("tileerror", function () {
      tileFailures += 1;
      if (tileFailures >= 4) showFallback("Map tiles could not load. The shipment addresses and GPS audit remain available.");
    });
    tiles.addTo(routeMap);
    shell.classList.add("is-map-ready");

    var plan = readPlannedRoute();
    var plannedCoordinates = planCoordinates(plan);
    if (plannedCoordinates) drawPlannedRoute(plan, plannedCoordinates);
    drawGpsTelemetry(readRoutePoints());

    if (routeBounds) {
      fitRoute();
      addFitControl();
    }
    window.setTimeout(function () { routeMap.invalidateSize(false); }, 100);
  }

  function locationErrorMessage(error) {
    if (!error) return "This device could not provide a location. No position was saved.";
    if (error.code === 1) return "Location permission was denied. Allow access in the browser, then try again.";
    if (error.code === 2) return "This device could not determine its position. Move to an area with better signal and retry.";
    if (error.code === 3) return "The location request timed out. Try again when the device has a stronger signal.";
    return "This device could not provide a location. No position was saved.";
  }

  function setCaptureBusy(button, busy) {
    button.disabled = busy;
    button.classList.toggle("is-loading", busy);
    if (busy) button.setAttribute("aria-busy", "true");
    else button.removeAttribute("aria-busy");
  }

  function initialiseGpsCapture() {
    var button = document.getElementById("capture-device-location");
    var saveButton = document.getElementById("save-device-location");
    var latitude = document.getElementById("gps-latitude");
    var longitude = document.getElementById("gps-longitude");
    var status = document.getElementById("gps-capture-status");
    if (!button || !saveButton || !latitude || !longitude || !status) return;

    latitude.value = "";
    longitude.value = "";
    saveButton.disabled = true;

    button.addEventListener("click", function () {
      if (!navigator.geolocation) {
        status.textContent = "This browser does not support device location. No position was saved.";
        status.className = "sf-location-status is-error";
        return;
      }

      setCaptureBusy(button, true);
      saveButton.disabled = true;
      status.textContent = "Locating this device…";
      status.className = "sf-location-status is-loading";

      navigator.geolocation.getCurrentPosition(function (position) {
        var lat = position.coords.latitude;
        var lng = position.coords.longitude;
        latitude.value = lat.toFixed(6);
        longitude.value = lng.toFixed(6);
        status.textContent = "Position ready · accuracy approximately " + Math.round(position.coords.accuracy) + " m. Confirm to save this telemetry point.";
        status.className = "sf-location-status is-success";
        saveButton.disabled = false;

        if (routeMap && typeof window.L !== "undefined") {
          if (deviceMarker) routeMap.removeLayer(deviceMarker);
          deviceMarker = window.L.marker([lat, lng], {
            icon: markerIcon("device", "GPS", "Unsaved device position"),
            keyboard: true,
            title: "Unsaved device position"
          }).addTo(routeMap).bindTooltip("Unsaved device position", { direction: "top" }).openTooltip();
          routeMap.setView([lat, lng], Math.max(routeMap.getZoom(), 15));
        }
        setCaptureBusy(button, false);
      }, function (error) {
        latitude.value = "";
        longitude.value = "";
        saveButton.disabled = true;
        status.textContent = locationErrorMessage(error);
        status.className = "sf-location-status is-error";
        setCaptureBusy(button, false);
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
