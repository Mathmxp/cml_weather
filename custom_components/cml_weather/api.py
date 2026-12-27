"""Read the CML map feed as data."""

from __future__ import annotations

import ast
import asyncio
import math
import re
from collections.abc import Mapping
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from types import MappingProxyType
from zoneinfo import ZoneInfo

from aiohttp import ClientSession, ClientTimeout

URL = "https://www.centrometeolombardo.com/Moduli/refx.php"
MAX_BYTES = 1_000_000
ROME = ZoneInfo("Europe/Rome")
FIELDS = {
    "temperature": 4,
    "temperature_max": 5,
    "temperature_min": 7,
    "humidity": 9,
    "dew_point": 14,
    "wind_speed": 25,
    "wind_gust_max": 26,
    "wind_bearing": 29,
    "pressure": 31,
    "rain_today": 37,
    "rain_month": 39,
    "rain_year": 40,
    "rain_rate": 41,
}
TIMESTAMP = re.compile(r"^var sdata_timestamp\s*=\s*(\d{1,12});", re.MULTILINE)


class FeedError(ValueError):
    """The feed cannot be interpreted safely."""


@dataclass(frozen=True)
class Station:
    """Station identity, metadata and its current observation."""

    id: str
    slug: str
    name: str
    province: str
    altitude: float | None
    observed_at: datetime | None
    values: Mapping[str, float]


def _array(source: str, name: str) -> list:
    assignments = re.findall(rf"^var {name}\s*=\s*(\[.*?\]);", source, re.MULTILINE | re.DOTALL)
    if len(assignments) != 1:
        raise FeedError(f"Expected one {name} assignment")
    try:
        rows = ast.literal_eval(assignments[0])
    except (ValueError, SyntaxError, RecursionError) as err:
        raise FeedError(f"Invalid {name} array") from err
    if not isinstance(rows, list) or not all(
        isinstance(row, list) and all(isinstance(value, str) for value in row) for row in rows
    ):
        raise FeedError(f"Invalid {name} rows")
    return rows


def _number(value: str) -> float | None:
    try:
        number = float(value)
    except ValueError:
        return None
    return number if math.isfinite(number) else None


def _observed_at(row: list[str], reference: datetime) -> datetime | None:
    if row[0] not in {"0", "1"} or len(row) < 4:
        return None
    try:
        local = datetime.strptime(f"{row[2]} {row[3]}", "%d/%m/%Y %H:%M")
    except ValueError:
        return None
    candidates = {local.replace(tzinfo=ROME, fold=fold).astimezone(UTC) for fold in (0, 1)}
    valid = [
        candidate
        for candidate in candidates
        if candidate.astimezone(ROME).replace(tzinfo=None) == local and candidate <= reference
    ]
    if not valid:
        return None
    if len(valid) == 1:
        return valid[0]
    # The feed also reports an age in whole minutes. Use it to distinguish
    # repeated local times when the clocks move back.
    if not row[1].isdigit():
        return None
    target = reference - timedelta(minutes=int(row[1][:8]))
    candidate = min(valid, key=lambda value: abs(value - target))
    return candidate if abs(candidate - target) < timedelta(minutes=2) else None


def parse_feed(source: str) -> dict[str, Station]:
    """Parse the two positional arrays without executing the response."""
    if len(source) > MAX_BYTES:
        raise FeedError("Oversized response")
    coords = _array(source, "coords")
    observations = _array(source, "datostazione")
    marker = TIMESTAMP.search(source)
    if not coords or len(coords) != len(observations) or marker is None:
        raise FeedError("Missing or mismatched station data")
    try:
        reference = datetime.fromtimestamp(int(marker[1]), UTC)
    except (ValueError, OSError, OverflowError) as err:
        raise FeedError("Invalid snapshot timestamp") from err

    stations = {}
    for meta, row in zip(coords, observations, strict=True):
        if len(meta) != 8 or not row:
            raise FeedError("Unexpected station row layout")
        slug, name, province, _, _, _, altitude, station_id = meta
        if not station_id.isascii() or not station_id.isdecimal() or not name:
            raise FeedError("Invalid station metadata")
        if station_id == "0":
            station_id = f"slug:{slug}"
        if station_id in stations:
            raise FeedError("Duplicate station ID")
        if row[0] == "0" and len(row) <= max(FIELDS.values()):
            raise FeedError("Truncated active observation")
        observed_at = _observed_at(row, reference)
        values = {}
        if row[0] == "0" and observed_at is not None:
            for field, index in FIELDS.items():
                if (value := _number(row[index])) is not None:
                    values[field] = value
        stations[station_id] = Station(
            station_id,
            slug,
            name,
            province,
            _number(altitude),
            observed_at,
            MappingProxyType(values),
        )
    return stations


async def async_fetch(session: ClientSession) -> dict[str, Station]:
    """Fetch one network snapshot with a bounded response size."""
    async with session.get(
        URL,
        params={"t": "all", "r": str(int(datetime.now(UTC).timestamp() * 1000))},
        timeout=ClientTimeout(total=15),
    ) as response:
        response.raise_for_status()
        body = bytearray()
        async for chunk in response.content.iter_chunked(32_768):
            body.extend(chunk)
            if len(body) > MAX_BYTES:
                raise FeedError("Oversized response")
        try:
            source = body.decode("utf-8-sig")
        except UnicodeDecodeError:
            source = body.decode("latin-1")
    return await asyncio.to_thread(parse_feed, source)
