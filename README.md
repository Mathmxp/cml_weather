# Centro Meteo Lombardo for Home Assistant

CML Weather adds observations from the Centro Meteo Lombardo real-time map
to Home Assistant. It discovers stations in the map feed, including Chiavenna,
and creates a device with a weather entity and sensors for each configured
station. It uses Home Assistant's HTTP client and needs no API key or separate
service. Configuration and entity names are available in English, Italian and
French.

## Installation

This repository is prepared for HACS custom repository installation once a
default branch with the integration is available on GitHub.

1. In HACS, open the menu and choose **Custom repositories**.
2. Enter `https://github.com/Mathmxp/cml_weather` and choose **Integration**.
3. Download **Centro Meteo Lombardo** and restart Home Assistant.

For manual installation, copy `custom_components/cml_weather` into the
`custom_components` folder of your Home Assistant configuration directory,
then restart Home Assistant.

## Configure a station

Go to **Settings → Devices & services → Add integration**. Select **Centro
Meteo Lombardo**, search for your station and select it. Repeat to add another
station. The station list covers the CML real-time map feed and can include
stations that are temporarily offline.

Entity IDs are assigned by Home Assistant and may vary. A Chiavenna setup can
include `weather.chiavenna`, `sensor.chiavenna_outdoor_temperature` and
`sensor.chiavenna_last_observation`.

## Measurements and updates

Sensors cover temperature and its daily extremes, relative humidity, dew
point, sea-level pressure, wind speed and bearing, daily maximum wind gust,
day/month/year rainfall, rain rate, observation time and station altitude.
Measurement sensors are added when the feed first supplies a value for that
station. Missing measurements become unavailable. The weather entity
reports supported observations and has an unknown condition. Forecasts,
current gust, visibility, solar radiation and UV index are outside the
verified CML mapping.

The default request interval is five minutes. Each station entry offers a
five-to-sixty-minute polling preference. The shortest enabled preference
controls the single shared network request. This interval controls fetching.
Each station sets its own observation cadence. Measurements expire after
15 minutes even when the next poll is later. The diagnostic timestamp
preserves the reported observation time when the feed continues to supply
it. CML reports local Italian time and resets its daily totals at local
midnight.

## Data terms and Recorder

Dati Rete CML - www.centrometeolombardo.com

CML's published terms reserve storage and redistribution of station
measurements to uses explicitly authorized by station owners. Confirm
automated polling terms with CML. This integration keeps observations in
memory, and Home Assistant Recorder can separately persist entity states
and weather attributes. For a live setup without storage authorization,
configure Recorder exclusions for **every** CML sensor and weather entity
before recording observations. Home Assistant's Recorder filters use
entity IDs. Check the exclusions again after adding or renaming entities.
For first setup, exclude both the `sensor` and `weather` domains temporarily
if you need to prevent Recorder writes while identifying the assigned IDs.
Domain-wide exclusions also affect entities from other integrations.

- [CML terms of use](https://www.centrometeolombardo.com/content.asp?ContentID=6705&ContentType=CML)
- [Home Assistant Recorder filters](https://www.home-assistant.io/integrations/recorder/#configure-filter)

## Troubleshooting

- If station discovery fails, verify that Home Assistant can reach
  `www.centrometeolombardo.com` over HTTPS.
- If a station is unavailable, compare its last observation with the
  [CML real-time map](https://www.centrometeolombardo.com/temporeale.php).
  Home Assistant resumes updating when fresh observations return.
- Download diagnostics from the integration menu to check the station's
  presence, field availability and the effective poll interval. Diagnostics
  omit weather readings.

See [CML data source notes](docs/data_source.md) for field mappings.
