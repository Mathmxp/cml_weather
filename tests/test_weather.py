"""Test that CML weather reports observations without inferred conditions."""

import pytest

from custom_components.cml_weather.weather import CmlWeather


@pytest.mark.asyncio
async def test_weather_attributes(snapshot, entry_factory):
    entry = entry_factory()
    entry.runtime_data.data = snapshot
    weather = CmlWeather(entry)
    assert weather.native_temperature == -1.2
    assert weather.native_dew_point == -2.6
    assert weather.wind_bearing == 110
    assert weather.native_wind_speed == 0
    assert weather.native_wind_gust_speed is None
    assert weather.condition is None
    assert not weather.supported_features
