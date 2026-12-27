# CML real-time map feed

The official [map client](https://www.centrometeolombardo.com/realtime/js/framework.js)
uses `/Moduli/refx.php?t=all&r=<unix-milliseconds>` for a full snapshot.
The HTTPS endpoint also responded without the cache-busting parameter.
It returns JavaScript variable assignments. CML Weather reads the two
required literal arrays with a size limit and validates their shape before
joining corresponding rows. It never evaluates JavaScript.

A live snapshot contained 509 rows in each array. Chiavenna is listed as
`chiavenna`, numeric ID `2988`, altitude 348 m. Coordinate rows contain
slug, name, province, two map coordinates, marker code, altitude in metres
and a numeric ID. Some rows use the numeric ID `0`; those use their unique
slug as the integration identifier.

Observation columns are zero-based. Meanings come from the official
client and [map guide](https://www.centrometeolombardo.com/temporeale.php).

| Columns | Meaning |
| --- | --- |
| 0–3 | Status, age in minutes, local date `DD/MM/YYYY`, local time `H:MM` |
| 4–8 | Current, daily maximum and its time, daily minimum and its time, °C |
| 9–13 | Same layout for relative humidity, % |
| 14–18 | Same layout for dew point, °C |
| 19–24 | Unverified fields |
| 25–30 | Current one-minute wind speed, daily maximum gust, its time, ten-minute wind value, bearing in degrees, compass sector. Speeds are km/h. |
| 31–36 | Sea-level pressure, auxiliary value, daily maximum and its time, daily minimum and its time. Pressures are hPa. |
| 37–40 | Daily rainfall, auxiliary value, monthly rainfall, annual rainfall. Totals are mm. |
| 41–44 | Current rain rate, daily maximum rate, its time, unverified field. Rates are mm/h. |

Status `0` is used by the map for valid data. Statuses `1` and `X`
were also observed. Empty fields represent missing values, while zero
is valid. The snapshot has separate epoch timestamps for station metadata,
observations and webcams. Observation time is converted from Europe/Rome;
during the repeated autumn hour the feed's age can disambiguate the time.

The map client also uses a versioned network refresh endpoint `t=ref&h=…`
and an archive endpoint `t=arc&d=…`. The tested refresh returned an HTML
wrapper with no changes for the supplied version. No documented public
JSON or per-station structured endpoint was found. The Chiavenna station
page presents its readings in an image. Repeated samples within a few
minutes retained the same Chiavenna observation, so its normal reporting
cadence remains unverified. Confirm permitted polling before wider use.
