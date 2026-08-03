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


@dataclass(frozen=True)
class AddressSuggestion:
    place_id: str
    label: str
    primary_text: str
    secondary_text: str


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
        self._place_cache: dict[str, ResolvedLocation] = {}
        self._lock = RLock()

    @staticmethod
    def _clean_text(value: Any) -> str:
        return " ".join(value.split()) if isinstance(value, str) else ""

    def suggest(self, query: str, *, limit: int = 6) -> list[AddressSuggestion]:
        normalized_query = " ".join(query.split())
        if len(normalized_query) < 3:
            return []

        payload = self._get_json(
            "/suggest",
            params={
                "input": normalized_query,
                "lang": "vi",
                "country": "VN",
                "limit": str(max(1, min(limit, 8))),
            },
        )
        predictions = payload.get("predictions")
        if not isinstance(predictions, list):
            raise GeocodingError("INVALID_RESPONSE")

        suggestions: list[AddressSuggestion] = []
        for prediction in predictions:
            if not isinstance(prediction, dict):
                continue
            place_id = self._clean_text(prediction.get("placeId"))
            if not place_id:
                continue
            structured = prediction.get("structuredFormatting")
            if not isinstance(structured, dict):
                structured = {}
            primary = next(
                (
                    value
                    for value in (
                        self._clean_text(prediction.get("mainText")),
                        self._clean_text(structured.get("mainText")),
                        self._clean_text(prediction.get("name")),
                        self._clean_text(prediction.get("text")),
                    )
                    if value
                ),
                "",
            )
            secondary = next(
                (
                    value
                    for value in (
                        self._clean_text(prediction.get("secondaryText")),
                        self._clean_text(structured.get("secondaryText")),
                        self._clean_text(prediction.get("description")),
                        self._clean_text(prediction.get("address")),
                    )
                    if value and value != primary
                ),
                "",
            )
            label = next(
                (
                    value
                    for value in (
                        self._clean_text(prediction.get("description")),
                        self._clean_text(prediction.get("address")),
                        self._clean_text(prediction.get("formattedAddress")),
                        self._clean_text(prediction.get("text")),
                    )
                    if value and (not primary or value != primary)
                ),
                ", ".join(value for value in (primary, secondary) if value),
            )
            label = label or primary
            if not label:
                continue
            suggestions.append(
                AddressSuggestion(
                    place_id=place_id,
                    label=label,
                    primary_text=primary or label,
                    secondary_text=secondary,
                )
            )
        return suggestions

    def resolve_place(self, place_id: str, *, fallback_address: str = "") -> ResolvedLocation:
        normalized_place_id = self._clean_text(place_id)
        if not normalized_place_id:
            raise GeocodingError("INVALID_PLACE_ID")
        with self._lock:
            cached = self._place_cache.get(normalized_place_id)
        if cached is not None:
            return cached

        resolved = self._get_json(
            "/place/resolve", params={"id": normalized_place_id, "lang": "vi"}
        )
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

        resolved_address = self._clean_text(result.get("address"))
        fallback = self._clean_text(fallback_address)
        location = ResolvedLocation(
            latitude=latitude,
            longitude=longitude,
            address=resolved_address or fallback,
        )
        if not location.address:
            raise GeocodingError("INVALID_RESPONSE")
        with self._lock:
            self._place_cache[normalized_place_id] = location
        return location

    def geocode(self, address: str) -> ResolvedLocation:
        normalized_address = " ".join(address.split())
        if len(normalized_address) < 2:
            raise GeocodingError("INVALID_ADDRESS")

        cache_key = normalized_address.casefold()
        with self._lock:
            cached = self._cache.get(cache_key)
        if cached is not None:
            return cached

        suggestions = self.suggest(normalized_address, limit=1)
        if not suggestions:
            raise GeocodingError("NO_MATCH")
        location = self.resolve_place(
            suggestions[0].place_id,
            fallback_address=suggestions[0].label or normalized_address,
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
