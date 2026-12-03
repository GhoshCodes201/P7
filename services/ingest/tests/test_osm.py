from ingest.osm import classify, normalize_feature, parse_osm_identity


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
