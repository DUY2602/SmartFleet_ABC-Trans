import pytest
import requests

from frontend.location_service import GeocodingError, GoGoDukGeocoder


class StubResponse:
    def __init__(self, payload, status_code=200):
        self.payload = payload
        self.status_code = status_code

    def json(self):
        return self.payload


class StubSession:
    def __init__(self, responses):
        self.responses = list(responses)
        self.calls = []

    def get(self, url, **kwargs):
        self.calls.append({"url": url, **kwargs})
        response = self.responses.pop(0)
        if isinstance(response, Exception):
            raise response
        return response


def test_geocoder_resolves_and_caches_vietnamese_address():
    session = StubSession(
        [
            StubResponse({"predictions": [{"placeId": "place-1", "text": "District 1"}]}),
            StubResponse(
                {
                    "result": {
                        "lat": 10.7769,
                        "lon": 106.7009,
                        "address": "Quận 1, Thành phố Hồ Chí Minh, Việt Nam",
                    }
                }
            ),
        ]
    )
    geocoder = GoGoDukGeocoder("secret-key", session=session)

    first = geocoder.geocode("  District   1 ")
    second = geocoder.geocode("district 1")

    assert first == second
    assert first.latitude == 10.7769
    assert first.longitude == 106.7009
    assert len(session.calls) == 2
    assert all(call["headers"] == {"X-API-Key": "secret-key"} for call in session.calls)


@pytest.mark.parametrize(
    ("response", "expected_code"),
    [
        (StubResponse({}, 401), "INVALID_API_KEY"),
        (StubResponse({}, 403), "INSUFFICIENT_SCOPE"),
        (StubResponse({}, 429), "RATE_LIMITED"),
        (requests.Timeout(), "TIMEOUT"),
    ],
)
def test_geocoder_returns_safe_provider_errors(response, expected_code):
    geocoder = GoGoDukGeocoder("secret-key", session=StubSession([response]))

    with pytest.raises(GeocodingError) as error:
        geocoder.geocode("District 1")

    assert error.value.code == expected_code


def test_suggestions_keep_full_address_context_and_resolve_canonical_address():
    session = StubSession(
        [
            StubResponse(
                {
                    "predictions": [
                        {
                            "placeId": "place-2",
                            "mainText": "123 Nguyễn Huệ",
                            "secondaryText": "Phường Bến Nghé, Quận 1, Hồ Chí Minh",
                            "description": (
                                "123 Nguyễn Huệ, Phường Bến Nghé, Quận 1, "
                                "Thành phố Hồ Chí Minh, Việt Nam"
                            ),
                        }
                    ]
                }
            ),
            StubResponse(
                {
                    "result": {
                        "lat": "10.7736",
                        "lon": "106.7032",
                        "address": (
                            "123 Nguyễn Huệ, Phường Bến Nghé, Quận 1, "
                            "Thành phố Hồ Chí Minh, Việt Nam"
                        ),
                    }
                }
            ),
        ]
    )
    geocoder = GoGoDukGeocoder("secret-key", session=session)

    suggestions = geocoder.suggest("123 Nguyễn Huệ")
    resolved = geocoder.resolve_place(
        suggestions[0].place_id, fallback_address=suggestions[0].label
    )

    assert suggestions[0].primary_text == "123 Nguyễn Huệ"
    assert "Quận 1" in suggestions[0].secondary_text
    assert resolved.address.startswith("123 Nguyễn Huệ")
    assert resolved.latitude == 10.7736
