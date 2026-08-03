from dataclasses import dataclass
from threading import RLock
from typing import Any

import requests


class GeocodingError(RuntimeError):
    """A safe, provider-independent geocoding failure."""

    def __init__(self, code: str) -> None:
        super().__init__(code)
        self.code = code


@dataclass(frozen=True)
class ResolvedLocation:
    latitude: float
    longitude: float
    address: str


class GoGoDukGeocoder:
    """Resolve Vietnamese addresses without exposing the API key to the browser."""

    _BASE_URL = "https://api.gogoduk.com/v1"

    def __init__(
        self,
        api_key: str,
        *,
        timeout: float = 8.0,
        session: requests.Session | None = None,
    ) -> None:
        self.api_key = api_key.strip()
        self.timeout = timeout
        self.session = session or requests.Session()
        self._cache: dict[str, ResolvedLocation] = {}
        self._lock = RLock()

    def geocode(self, address: str) -> ResolvedLocation:
        normalized_address = " ".join(address.split())
        if len(normalized_address) < 2:
            raise GeocodingError("INVALID_ADDRESS")

        cache_key = normalized_address.casefold()
        with self._lock:
            cached = self._cache.get(cache_key)
        if cached is not None:
            return cached

        suggestion = self._get_json(
            "/suggest",
            params={"input": normalized_address, "lang": "vi", "country": "VN"},
        )
        predictions = suggestion.get("predictions")
        if not isinstance(predictions, list) or not predictions:
            raise GeocodingError("NO_MATCH")

        first_prediction = predictions[0]
        if not isinstance(first_prediction, dict):
            raise GeocodingError("INVALID_RESPONSE")
        place_id = first_prediction.get("placeId")
        if not isinstance(place_id, str) or not place_id:
            raise GeocodingError("INVALID_RESPONSE")

        resolved = self._get_json("/place/resolve", params={"id": place_id, "lang": "vi"})
        result = resolved.get("result")
        if not isinstance(result, dict):
            raise GeocodingError("INVALID_RESPONSE")

        try:
            latitude = float(result["lat"])
            longitude = float(result["lon"])
        except (KeyError, TypeError, ValueError) as exc:
            raise GeocodingError("INVALID_RESPONSE") from exc

        if not 8 <= latitude <= 24 or not 102 <= longitude <= 110:
            raise GeocodingError("OUTSIDE_SERVICE_AREA")

        resolved_address = result.get("address")
        location = ResolvedLocation(
            latitude=latitude,
            longitude=longitude,
            address=(
                resolved_address.strip()
                if isinstance(resolved_address, str) and resolved_address.strip()
                else normalized_address
            ),
        )
        with self._lock:
            self._cache[cache_key] = location
        return location

    def _get_json(self, path: str, *, params: dict[str, str]) -> dict[str, Any]:
        if not self.api_key:
            raise GeocodingError("NOT_CONFIGURED")
        try:
            response = self.session.get(
                f"{self._BASE_URL}{path}",
                params=params,
                headers={"X-API-Key": self.api_key},
                timeout=self.timeout,
            )
        except requests.Timeout as exc:
            raise GeocodingError("TIMEOUT") from exc
        except requests.RequestException as exc:
            raise GeocodingError("UNAVAILABLE") from exc

        if response.status_code == 401:
            raise GeocodingError("INVALID_API_KEY")
        if response.status_code == 403:
            raise GeocodingError("INSUFFICIENT_SCOPE")
        if response.status_code == 429:
            raise GeocodingError("RATE_LIMITED")
        if not 200 <= response.status_code < 300:
            raise GeocodingError("UPSTREAM_ERROR")

        try:
            payload = response.json()
        except (TypeError, ValueError) as exc:
            raise GeocodingError("INVALID_RESPONSE") from exc
        if not isinstance(payload, dict):
            raise GeocodingError("INVALID_RESPONSE")
        return payload
