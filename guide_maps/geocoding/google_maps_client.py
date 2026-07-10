"""Google Maps Places API client."""

from __future__ import annotations

import os
from typing import Any

import requests

from guide_maps.core.config import load_google_maps_config
from guide_maps.core.utils import as_text, clean_placeholder_key

from .schemas import POICandidate


class GoogleMapsClientError(RuntimeError):
    pass


class GoogleMapsClient:
    """Google Maps Places API – Text Search.

    Returns WGS84 coordinates directly (no GCJ-02 offset).
    """

    endpoint = "https://maps.googleapis.com/maps/api/place/textsearch/json"

    def __init__(self, api_key: str | None = None, timeout: int = 12):
        config = load_google_maps_config()
        self.api_key = (
            api_key
            or os.environ.get("GOOGLE_MAPS_API_KEY")
            or clean_placeholder_key(config.get("api_key"))
        )
        self.timeout = int(timeout or config.get("timeout") or 12)
        if not self.api_key:
            raise GoogleMapsClientError(
                "Google Maps API key is not set. "
                "Fill config.local.json or set GOOGLE_MAPS_API_KEY."
            )

    def search_text(
        self, keyword: str, city: str, offset: int = 20
    ) -> list[POICandidate]:
        """Search for places by keyword within a city context."""
        query = f"{keyword} {city}"
        params = {
            "query": query,
            "key": self.api_key,
            "language": "zh-CN",
        }
        response = requests.get(self.endpoint, params=params, timeout=self.timeout)
        response.raise_for_status()
        payload: dict[str, Any] = response.json()

        status = payload.get("status", "")
        if status not in ("OK", "ZERO_RESULTS"):
            error_msg = payload.get("error_message") or status
            raise GoogleMapsClientError(
                f"Google Places search failed for {keyword!r}: {error_msg}"
            )

        candidates: list[POICandidate] = []
        for item in payload.get("results", [])[:offset]:
            geometry = item.get("geometry", {})
            location = geometry.get("location", {})
            lat = location.get("lat")
            lng = location.get("lng")
            if lat is None or lng is None:
                continue

            candidates.append(
                POICandidate(
                    poi_id=str(item.get("place_id") or ""),
                    name=str(item.get("name") or ""),
                    address=as_text(item.get("formatted_address")),
                    province="",
                    city=city,
                    district="",
                    type=self._primary_type(item),
                    typecode="",
                    lng=float(lng),
                    lat=float(lat),
                    coord_system="wgs84",
                    raw=item,
                )
            )
        return candidates

    @staticmethod
    def _primary_type(item: dict[str, Any]) -> str:
        """Flatten Google Places types into a human-readable category."""
        types = item.get("types", [])
        # Remove generic / administrative types
        skip = {
            "point_of_interest",
            "establishment",
            "premise",
            "political",
            "sublocality",
            "sublocality_level_1",
        }
        filtered = [t for t in types if t not in skip]
        if not filtered:
            return "point_of_interest"
        # Prefer the most specific type (last in the list)
        return str(filtered[-1]).replace("_", " ")
