"""Test literal parsing and station availability."""

from datetime import UTC, datetime

import pytest

from custom_components.cml_weather.api import FeedError, parse_feed


def test_station_fields(snapshot):
    station = snapshot["98765"]
    assert station.name == "Example Station"
    assert station.altitude == 123
    assert station.observed_at == datetime(2026, 1, 15, 7, 56, tzinfo=UTC)
    assert station.values["temperature"] == -1.2
    assert station.values["wind_speed"] == 0
    assert station.values["rain_today"] == 0
    assert station.values["wind_gust_max"] == 11.2
    assert snapshot["slug:offline"].observed_at is None
    assert not snapshot["slug:offline"].values


def test_missing_values(feed):
    snapshot = parse_feed(feed.replace("'84'", "''"))
    assert "humidity" not in snapshot["98765"].values


@pytest.mark.parametrize(
    ("old", "new"),
    [
        ("var coords", "var other"),
        ("['X']", "launch()"),
        (", ['X']", ""),
        ("'8:56', '-1.2'", "'8:56', None"),
    ],
)
def test_malformed_snapshot(feed, old, new):
    with pytest.raises(FeedError):
        parse_feed(feed.replace(old, new))


def test_repeated_autumn_hour(feed):
    epoch = int(datetime(2026, 10, 25, 1, 12, tzinfo=UTC).timestamp())
    repeated = feed.replace("15/01/2026", "25/10/2026").replace("8:56", "2:11")
    repeated = repeated.rsplit("=", 1)[0] + f"= {epoch};"
    assert parse_feed(repeated)["98765"].observed_at == datetime(2026, 10, 25, 1, 11, tzinfo=UTC)
    first = repeated.replace("'0', '1'", "'0', '61'", 1)
    assert parse_feed(first)["98765"].observed_at == datetime(2026, 10, 25, 0, 11, tzinfo=UTC)
