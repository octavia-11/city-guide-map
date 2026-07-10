"""Resolve user-provided POI names to stable, reviewable coordinates.

Supports AMap (GCJ-02) and Google Maps (WGS84) via a common resolver.
"""

from __future__ import annotations

from typing import Union

from difflib import SequenceMatcher

from .coordinate_transform import amap_to_wgs84
from .schemas import AMapPOICandidate, POICandidate, ResolvedPOI

_Candidate = Union[AMapPOICandidate, POICandidate]


class POIResolver:
    def __init__(self, client, source: str = "amap"):
        self.client = client
        self.source = source
        self._is_google = source.startswith("google")

    def resolve_many(
        self, names: list[str], city: str, limit: int = 5
    ) -> list[ResolvedPOI]:
        return [self.resolve_one(name, city=city, limit=limit) for name in names]

    def resolve_one(self, input_name: str, city: str, limit: int = 5) -> ResolvedPOI:
        candidates = self.client.search_text(input_name, city=city)
        ranked = sorted(
            (
                (self._score(input_name, city, candidate), candidate)
                for candidate in candidates
            ),
            key=lambda item: item[0],
            reverse=True,
        )
        if not ranked:
            return ResolvedPOI(
                input_name,
                None,
                self.source,
                None,
                None,
                None,
                None,
                None,
                None,
                None,
                None,
                None,
                None,
                0.0,
                "not_found",
                True,
                [],
            )

        confidence, best = ranked[0]

        # Coordinate handling: Google returns WGS84 directly;
        # AMap returns GCJ-02 which must be converted.
        if self._is_google:
            lng_wgs84, lat_wgs84 = self._lng(best), self._lat(best)
            lng_gcj02, lat_gcj02 = lng_wgs84, lat_wgs84
        else:
            lng_gcj02_val = self._lng(best)
            lat_gcj02_val = self._lat(best)
            lng_wgs84, lat_wgs84 = amap_to_wgs84(lng_gcj02_val, lat_gcj02_val)
            lng_gcj02, lat_gcj02 = lng_gcj02_val, lat_gcj02_val

        ambiguous = len(ranked) > 1 and ranked[0][0] - ranked[1][0] < 0.08
        needs_review = confidence < 0.78 or ambiguous
        status = "resolved_review" if needs_review else "resolved"
        return ResolvedPOI(
            input_name=input_name,
            resolved_name=best.name,
            source=self.source,
            poi_id=best.poi_id,
            address=best.address,
            province=best.province,
            city=best.city,
            district=best.district,
            type=best.type,
            typecode=best.typecode,
            lng_gcj02=lng_gcj02,
            lat_gcj02=lat_gcj02,
            lng_wgs84=lng_wgs84,
            lat_wgs84=lat_wgs84,
            confidence=round(confidence, 3),
            status=status,
            needs_review=needs_review,
            candidates=[
                self._candidate_summary(candidate, score)
                for score, candidate in ranked[:limit]
            ],
        )

    # -- scoring --------------------------------------------------------

    def _score(
        self, input_name: str, city: str, candidate: _Candidate
    ) -> float:
        query = _normalize(input_name)
        name = _normalize(candidate.name)
        address = _normalize(candidate.address)
        candidate_city = _normalize(candidate.city)
        expected_city = _normalize(city)
        name_score = SequenceMatcher(None, query, name).ratio()
        contains_score = 0.18 if query in name or name in query else 0.0
        city_score = (
            0.35
            if expected_city in candidate_city or expected_city in address
            else -0.60
        )
        type_score = (
            0.08
            if any(
                word in _normalize(candidate.type)
                for word in (
                    "酒吧",
                    "餐饮",
                    "咖啡",
                    "茶",
                    "娱乐",
                    "风景",
                    "景点",
                    "bar",
                    "restaurant",
                    "cafe",
                    "coffee",
                    "park",
                    "museum",
                )
            )
            else 0.0
        )
        address_score = 0.04 if address else 0.0
        return max(
            0.0,
            min(
                1.0,
                name_score + contains_score + city_score + type_score + address_score,
            ),
        )

    # -- helpers -------------------------------------------------------

    @staticmethod
    def _lng(candidate: _Candidate) -> float:
        if isinstance(candidate, AMapPOICandidate):
            return candidate.lng_gcj02
        return candidate.lng

    @staticmethod
    def _lat(candidate: _Candidate) -> float:
        if isinstance(candidate, AMapPOICandidate):
            return candidate.lat_gcj02
        return candidate.lat

    def _candidate_summary(
        self, candidate: _Candidate, score: float
    ) -> dict:
        summary: dict = {
            "score": round(score, 3),
            "poi_id": candidate.poi_id,
            "name": candidate.name,
            "address": candidate.address,
            "city": candidate.city,
            "district": candidate.district,
            "type": candidate.type,
        }
        if isinstance(candidate, AMapPOICandidate):
            summary["lng_gcj02"] = candidate.lng_gcj02
            summary["lat_gcj02"] = candidate.lat_gcj02
        else:
            summary["lng_wgs84"] = candidate.lng
            summary["lat_wgs84"] = candidate.lat
        return summary


def _normalize(value: str) -> str:
    return "".join(str(value).lower().split())
