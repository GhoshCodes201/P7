import json

from ingest.osm import (
    classify,
    iter_places,
    normalize_feature,
    normalize_place,
    parse_osm_identity,
    slugify,
)


def make_feature(properties: dict, coordinates: tuple[float, float] = (77.2, 28.6)) -> dict:
    return {
        "type": "Feature",
        "geometry": {"type": "Point", "coordinates": list(coordinates)},
        "properties": properties,
    }


def test_parse_osm_identity_type_id() -> None:
    assert parse_osm_identity({"@type": "n", "@id": 123}) == ("n", 123)
    assert parse_osm_identity({"@type": "way", "@id": "456"}) == ("w", 456)


def test_parse_osm_identity_slash_format() -> None:
    assert parse_osm_identity({"id": "relation/789"}) == ("r", 789)


def test_parse_osm_identity_prefixed_format() -> None:
    assert parse_osm_identity({"id": "n123"}) == ("n", 123)
    assert parse_osm_identity({"id": "w456"}) == ("w", 456)


def test_parse_osm_identity_rejects_unknown() -> None:
    assert parse_osm_identity({"@type": "x", "@id": 1}) is None
    assert parse_osm_identity({"@id": 1}) is None


def test_classify_tourism_and_amenity() -> None:
    assert classify({"tourism": "museum"}) == "museum"
    assert classify({"amenity": "restaurant"}) == "food"
    assert classify({"leisure": "park"}) == "park"
    assert classify({"building": "yes"}) is None


def test_normalize_feature() -> None:
    poi = normalize_feature(
        make_feature(
            {
                "@type": "n",
                "@id": "42",
                "name": "India Gate",
                "name:hi": "इंडिया गेट",
                "tourism": "attraction",
            }
        )
    )
    assert poi is not None
    assert poi.osm_type == "n"
    assert poi.osm_id == 42
    assert poi.name == "India Gate"
    assert poi.name_local == "इंडिया गेट"
    assert poi.kind == "attraction"
    assert (poi.lat, poi.lon) == (28.6, 77.2)
    assert poi.tags["tourism"] == "attraction"


def test_normalize_feature_uses_top_level_id() -> None:
    feature = make_feature({"name": "Paro", "place": "city"})
    feature["id"] = "n247439158"

    place = normalize_place(feature)
    assert place is not None
    assert (place.osm_type, place.osm_id) == ("n", 247439158)


def test_normalize_skips_unnamed_or_unknown() -> None:
    assert normalize_feature(make_feature({"@type": "n", "@id": 1})) is None
    assert (
        normalize_feature(make_feature({"@type": "n", "@id": 1, "name": "X", "building": "yes"}))
        is None
    )


def test_normalize_skips_non_point() -> None:
    feature = make_feature({"@type": "w", "@id": 1, "name": "X", "tourism": "attraction"})
    feature["geometry"] = {"type": "LineString", "coordinates": [[77.0, 28.0], [77.1, 28.1]]}
    assert normalize_feature(feature) is None


def test_slugify() -> None:
    assert slugify("New Delhi") == "new-delhi"
    assert slugify("Café Colony") == "cafe-colony"
    assert slugify("!!!") == "place"


def test_normalize_place() -> None:
    place = normalize_place(
        make_feature(
            {
                "@type": "n",
                "@id": "100",
                "name": "गोवा",
                "name:en": "Goa",
                "place": "city",
                "is_in:state": "Goa",
            }
        )
    )
    assert place is not None
    assert place.name == "Goa"
    assert place.slug == "goa"
    assert place.kind == "city"
    assert place.state == "Goa"
    assert (place.lat, place.lon) == (28.6, 77.2)


def test_normalize_place_skips_non_places() -> None:
    suburb = make_feature({"@type": "n", "@id": 1, "name": "X", "place": "suburb"})
    unnamed = make_feature({"@type": "n", "@id": 1, "place": "town"})
    assert normalize_place(suburb) is None
    assert normalize_place(unnamed) is None


def test_iter_places_reads_geojsonseq(tmp_path) -> None:
    path = tmp_path / "features.geojsonseq"
    feature = make_feature({"@type": "n", "@id": "7", "name": "Hampi", "place": "village"})
    path.write_text("\x1e" + json.dumps(feature) + "\n", encoding="utf-8")

    places = list(iter_places(path))
    assert len(places) == 1
    assert places[0].name == "Hampi"
    assert places[0].kind == "village"
