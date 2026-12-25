# Bay Area Weather for Lapis

A living wallpaper for the **400 × 240 monochrome display on Lapis**. Watch rain hit the bay, a cable car crest Nob Hill, or snow drift across Lake Tahoe. The clock stays still as you tilt the scene, and the eight LEDs follow the weather and time of day.

![Animated Golden Gate Bridge in a night storm with rain and a localized lightning strike](docs/images/storm.gif)

[Install on Lapis](#install-on-lapis) · [Screenshots](#screenshots) · [Controls](#controls) · [Weather Atlas](#weather-atlas) · [Update or uninstall](#update-or-uninstall)

- **20 animated California landscapes** with a gallery, favorites, automatic rotation and two-axis tilt.
- **Six-hour and seven-day forecasts**, NWS alerts, a radar loop, observed tides, air quality and a planetarium.
- **No account or API key required.** Starts with San Francisco weather. IP-based location is optional and off by default.

## Install on Lapis

Run these commands as the regular Lapis user in a device terminal. No root access needed.

```bash
git clone https://github.com/Dhwanit2501/lapis-weather.git
cd lapis-weather
./install.sh
```

The installer tests a staged copy offline, installs the app and starts its systemd user service. It replaces any earlier **Bay Area Weather** installation, not your settings or the system Home screen. To check compatibility without installing anything, run `./install.sh --check` instead.

Open **Bay Area Weather** in the app switcher (double Back from Home). Leave the device still briefly to calibrate tilt. Swipe left or right to browse, hold **A** for the gallery, or lightly tap the fingerprint sensor for the forecast. **Click** the sensor on the wallpaper to preview all eight weather effects.

**Requirements:** a Lapis device with the `ai.pamir.Lapis1` app-window API, systemd user services, Bash, curl, Git, Python 3.12+ with time-zone data, Pillow with FreeType variable-font support, and dbus-fast. Tested with Python 3.13, Pillow 13 and dbus-fast 4 on Lapis. Internet is needed for live data. This is a community app, not a firmware replacement.

<details>
<summary>Missing a Python package?</summary>

The launcher checks the system Python and matching packages in the Nix store. If a dependency is missing, ask your Lapis assistant to install Pillow and dbus-fast for the Python version reported by `/usr/bin/python3 --version`. On a Lapis workspace with Python 3.13 and the matching nixpkgs revision, you can use:

```bash
nix profile install --profile "$LAPIS_WORKSPACE_NIX_PROFILE" \
  "github:NixOS/nixpkgs/$LAPIS_NIXPKGS_REV#python313Packages.pillow" \
  "github:NixOS/nixpkgs/$LAPIS_NIXPKGS_REV#python313Packages.dbus-fast"
./install.sh --check
```

Then rerun `./install.sh`. A preview can be rendered without starting a second app window; see [development](#development).

</details>

## Screenshots

These are frames from the app renderer, enlarged 2× with the system toolbar cropped out. Weather values are examples, not current observations. The GIF above contains a brief lightning effect.

| Golden Gate Bridge · sun | Lake Tahoe · snow |
| :-- | :-- |
| ![Golden Gate Bridge in sunshine](docs/images/golden-gate.png) | ![Snow over Emerald Bay, Lake Tahoe](docs/images/tahoe.png) |
| **Pacifica · coastal fog** | **Point Reyes · lighthouse at night** |
| ![Fog along the Pacifica cliffs](docs/images/pacifica.png) | ![Point Reyes Lighthouse under a starry sky](docs/images/point-reyes.png) |
| **Cable Car · Nob Hill** | **Yosemite · Tunnel View** |
| ![Cable car passing the hilltop houses](docs/images/cable-car.png) | ![Yosemite Valley in the afternoon](docs/images/yosemite.png) |
| **Gallery** | **Hourly forecast** |
| ![Favorite a scene in the horizontal carousel](docs/images/gallery.png) | ![Six hourly temperatures and rain chances](docs/images/forecast.png) |
| **Weather Atlas** | **Planets & Moon** |
| ![The eight Weather Atlas sections](docs/images/atlas.png) | ![Planet bearings, moonrise, moonset and meteor calendar](docs/images/planetarium.png) |

## All 20 scenes

The default rotation changes at Pacific midnight, in this order:

1. Golden Gate Bridge · Painted Ladies · Sutro Tower · Pacifica · Point Reyes Lighthouse
2. Muir Woods · Bay Bridge · Lombard Street · Cable Car · Twin Peaks
3. Lake Tahoe · Yosemite · Big Sur · Palace of Fine Arts · Alcatraz Island
4. Chinatown · Fisherman's Wharf · Monterey · Napa Valley · Santa Cruz

## Controls

Open **Bay Area Weather** from the app switcher (Back twice from Home).
Press Back once to switch away. The wallpaper leaves the system toolbar free.

| On the wallpaper | Action |
| --- | --- |
| A, or swipe left/right | Browse the next/previous scene until the next rotation |
| Hold the fingerprint sensor | Return to the scheduled scene |
| Hold A for at least 0.65 seconds, then release | Open the landscape gallery |
| Swipe up/down | Cycle clock + weather, weather only, or artwork only |
| Light tap, without clicking | Open the six-hour forecast |
| Physically click the fingerprint button | Start the weather and LED demo |

**Gallery:** swipe left/right to browse thumbnails. Swipe up to favorite or
unfavorite the highlighted scene. Press A to apply, or tap to cancel. Favorites
are saved immediately, even if you cancel. You can also tap the wallpaper and
swipe up from any forecast page to open the gallery.

**Forecast:** swipe left from the hourly forecast for the week, or swipe right
for NWS alerts when present. The week includes precipitation chances, next-hour
rain or snow, UV, US AQI and time to sunrise or sunset. Tap to close.

### Weather Atlas

Lightly tap the fingerprint sensor for the hourly forecast,
then physically click the fingerprint button (or hold A for 0.65 s and release).
Swipe in any direction to select, then A opens the highlighted page. In a page,
swipe left/right to switch sections, A to return to the index, tap to close.
On Ocean & tides and Field notes, swipe up/down to change site without changing
the wallpaper. Radar is always the Bay Area, independent of weather mode.

| Page | What it shows |
| --- | --- |
| Bay radar | The last available KMUX reflectivity scans in chronological order, Pacific timestamps, intensity key and a longer pause at the newest scan. Radar echoes can include clutter, not just rain. |
| Microclimates | 20 modeled local temperatures and conditions, on one scale; nearby places may share a forecast grid cell. |
| Ocean & tides | Observed vs predicted feet above MLLW at the **same** reference gauge and sample time. Solid line: observed; dashed: predicted. P = preliminary, V = verified. H/L are the next predicted turns, +1 means tomorrow. Offshore data are not surf forecasts. |
| Field notes | Seven rolling 24-hour rain bins, estimated wetness, stage at Tahoe City or flow at Happy Isles on the Merced, and nearby mountain snow reports. Gauge arrows compare with a day earlier. |
| Sunrise & sunset | Color potential out of 100 for four sun events, with a suggested photography interval. A heuristic, not a probability. |
| Air quality | Modeled US AQI, PM2.5, PM10 and ozone with independent 24-hour sparklines. Suggestions use forecast weather and outdoor AQI, not indoor measurements. |
| Stargazing | Ranked dark hours within the next 24 hours, clouds, moonlight, meteor season and Milky Way core contrast. Allow for light pollution and terrain. |
| Planets & Moon | Current computed bearings and altitudes for the five classical planets (not a guarantee of visibility), Moon phase and daily rise/set, next approximate meteor peak and dark-sky core geometry. |

### Planning and settings

**Golden Window:** tap, then swipe down once. Swipe horizontally for walking,
cycling, washing a car, photography, stargazing, opening windows or beach weather. The solid
bar is the best qualifying time in the next 24 hours; outlines show alternatives.
Suggestions use Open-Meteo hourly forecasts refreshed every 15 minutes, not
measurements or a guarantee of safety. Car washing checks the next 24 hours of
rain risk after the wash. Ventilation requires outdoor AQI data. Beach weather
is not a surf or water safety forecast; always check local warnings.

**Leave by:** tap, then swipe down twice. Press A to set or edit one local trip.
Swipe up/down to select hour, minutes, travel time, extra time, repetition or
arrival weather station. Swipe horizontally to change a value. The hour wraps
through AM and PM. Press A to save; tap to discard edits. Repeat options are
Once, Weekdays, Every day and Off. Select Off and save to cancel. Tap to close.

The top of the editor previews the next achievable departure in Pacific time.
Leave by = arrival time minus your travel estimate and extra time. Times use
five-minute steps. Choose SF, Tahoe or Yosemite for the forecast at arrival.
There is no route tracking, live traffic estimate, calendar connection or account.
The plan stays in ~/.config/bay-area-weather/departure.json; only public forecast
station coordinates, not trip times, go to weather services. The wallpaper
shows a reminder starting 30 minutes before departure and for five minutes
afterwards. The two outer LEDs gradually turn from green to amber. Reminders
are visual, while the wallpaper is on screen, not background alarms.

**Lift to reveal:** leave the device still for calibration when opening the
wallpaper. After 30 seconds only the scene counter and progress bar fade away.
The clock, date, weather and location stay visible. Lift or tilt to reveal the counter and next
planned departure. Tilt about 5° from rest to start moving the view. Tilt sideways,
forward/back or diagonally: the foreground moves up to 22 pixels horizontally
and 14 vertically in each direction. The distant sky moves less, while the
clock and weather stay fixed. Return to within 3° of the starting
angle to fade the extra details again. A light tap still opens
the forecast. Under Settings → Motion & trips (page 5), turn off Lift to reveal
to keep all details visible, disable tilt or departure LEDs, or choose a 15-, 30-,
45- or 60-minute notice. The sensor is released while hidden or saving battery.

**Demo:** eight illustrative conditions, ten seconds each. Swipe left/right to
skip forward/back, or press A to advance. The countdown is for the current
condition. Click again or tap to exit immediately. The live feed stays separate.

**Settings:** tap the wallpaper, then press A. Swipe up/down to select across
six sections; A or horizontal swipes change a value. Tap to close. Settings
save at ~/.config/bay-area-weather/settings.json. Old hourly, mountain, dimming
and seasonal choices are preserved.

- Rotation: daily, hourly, 15 or 5 minutes. Shuffle deals each scene once per
  cycle. Favorites only requires at least one favorite. The default is the
  original ordered daily rotation. A manual override resets at the next boundary.
- Living weather (page 6): from the first setting, swipe up to wrap to the
  last page. Weather source cycles through Home, Landscape, Hybrid, Redwood City
  and Auto IP. **Redwood City** pins the forecast to 37.4852° N, 122.2364° W
  on every wallpaper, without IP lookups or a mountain override.
  **Auto IP** uses [ipwho.is](https://ipwho.is/) over HTTPS to estimate the city
  of the Lapis device’s public network, not your phone or GPS. A VPN, proxy,
  or mobile network can return a different city. Checks run when first shown
  and every 15 minutes while visible, catching up on return. Select Home or
  another weather source to stop lookups. **Auto IP · Home** means the exact
  public IP matches the one saved for Redwood City. Other public addresses
  use the provider's city estimate. An ISP address change can break a match.
  Only a salted fingerprint of the enrolled address is kept in
  ~/.config/bay-area-weather/home-network.json. There is no travel history.
  No home IP is bundled. To associate your current public IP **with Redwood City**,
  run `python3 -c 'import auto_location; auto_location.remember_home()'` in
  `~/.local/share/bay-area-weather/`. Skip this if you live elsewhere. Removing the
  file restores unmodified IP detection on the next check. Failed checks retry
  after two minutes, showing Last city (up to six hours), then SF fallback.
  The provider sees the connection IP. Only the forecast coordinates go to
  weather providers. US alerts apply only in the US. In Auto IP the wallpaper
  clock, weather, forecasts, lighting and sky follow the estimated time zone.
  This does not change the OS clock. Rotation, California Atlas locations,
  Bay radar and saved Leave by plans remain Pacific.
  **Home** retains San Francisco conditions and the existing optional Local
  mountain weather exception for Tahoe/Yosemite. **Landscape** follows the
  displayed scene for weather, forecast, LEDs and sky. **Hybrid** keeps SF
  weather, LEDs and forecast while the illustration follows its own place;
  look next to the location pin for the scene condition. Missing local weather
  is not silently replaced with SF data. Scene-specific water, fog and ground
  details remain tied to the depicted place. Ocean & low clouds and Landscape
  memory can be disabled separately. Sunset glow subtly warms high-scoring
  sunsets only; the calibrated clear afternoon center stays RGB 173,93,0.
- Optional cinematic motion moves the background and foreground separately.
  The separate Hide details after 30s setting hides the extra details even without
  motion sensing, and makes a first tap restore them instead of opening the forecast.
  Wildlife, traffic, weather effects and LEDs have separate switches.
- Bedtime dimming reduces LED brightness from 88 to 30, by default from 10 PM to
  7 AM Pacific. Adjust either hour; equal times disable the quiet interval.
  Sunrise light eases up when quiet hours end close to sunrise. It does not wake
  the device. Battery saver targets 12 FPS and caps LED brightness at 20 only
  while discharging at 1–20%. Turn it off to keep full speed at low charge.
- Holiday decorations: ornaments Dec 20–26, Halloween bats and a pumpkin Oct 31,
  sparks Dec 31, Jan 1 and July 4. Text uses [Inter](fonts/OFL.txt).

## Motion and light

Scene changes slide; live weather transitions dissolve. Wind affects clouds,
rain, whitecaps and tree crowns. Rain leaves fading puddles; poor visibility
and air quality soften the distance. Watch for whales at Pacifica, mule deer
and an eagle in Yosemite, a morning delivery truck at the Painted Ladies,
weekday bridge traffic and fewer lit windows late at night. These are animated
illustrations, not wildlife sightings or live traffic reports.

The night sky uses a local astronomical approximation for stars, lunar visibility
and phase, meteor shower seasons and visible eclipses. The sky is compressed to
fit the artwork. Meteor streaks are illustrative, not individual predictions.

| Current weather | Light strip |
| --- | --- |
| Sunny | Peach dawn, golden morning, yellow-gold afternoon, pink-orange sunset, violet twilight |
| Partly cloudy | Softer time-of-day gradients with drifting brightness |
| Clear at night | Indigo |
| Overcast / fog | Slate blue / drifting mist |
| Drizzle, rain, or showers | Blue impacts follow the larger droplets on screen |
| Thunderstorm | Brief orange-yellow flashes synchronized with branching bolts, fading to amber over blue rain |
| Snow | A slow, cool-white wave |

The wallpaper targets the display's maximum rate (40 FPS on this Lapis). It
prepares one frame ahead while visible, sends only on request, and stops rendering
when hidden. Actual FPS depends on display requests and rendering load.

The living scenes keep their motion even with the text hidden. Sky and distant
weather render behind the scenery, then water, the landmark, low mist, precipitation,
and the clock are composited at native pixel resolution. During a thunderstorm,
lightning is localized; the panel never inverts the entire frame.

The light strip only follows the weather while the app is on screen. System
indicators and Stealth take priority. Weather updates every 10 minutes and
shows as unavailable after 90 minutes without a successful refresh. Weather
model data by [Open-Meteo](https://open-meteo.com/), rounded to whole °F.
The seven-day outlook, CAMS air-quality model via Open-Meteo and
[NWS bulletins](https://www.weather.gov/) refresh independently of the main
conditions. Missing data is omitted or marked unavailable; this wallpaper is
not an emergency notification system.

Coastal scenes prefer fresh [NOAA CO-OPS](https://tidesandcurrents.noaa.gov/)
water levels, falling back to harmonic predictions. The week page always labels
its prediction separately. Gauges are nearby proxies, including SF for Pacifica
and the Bay, and Monterey for Big Sur and Santa Cruz. [NDBC](https://www.ndbc.noaa.gov/)
wind/swell affects the exposed coast, not sheltered inner Bay scenes. Stale
readings expire independently (30 minutes for gauges, 90 for buoys).
[NOAA Aviation Weather](https://aviationweather.gov/data/api/) visibility and
ceilings inform animated fog. These are airport observations, not visibility
at the landmarks. [NOAA KMUX](https://opengeo.ncep.noaa.gov/geoserver/kmux/ows)
radar loads only on demand, refreshes every five minutes while on its page,
flags old loops and never extrapolates motion between scans.

Field notes use [USGS Water Data](https://waterdata.usgs.gov/) provisional
stage/flow, [NRCS Fallen Leaf](https://wcc.sc.egov.usda.gov/) and
[CDEC Gin Flat](https://cdec.water.ca.gov/) snow depth where available. A rim
station is not a valley measurement. Rain, ground wetness, frost, new snow,
melting, dew and fallen leaves are modeled or illustrated. The seven-day
history and observations are cached in ~/.cache/bay-area-weather/terrain/.
Sky scores and air trends reuse hourly weather and CAMS forecasts. Astronomy
runs offline. The California sites use fixed public coordinates; no account or GPS needed.

Bay Bridge and
Alcatraz ferries animate for five minutes after selected scheduled departures,
not from location tracking. Schedule sources: [San Francisco Bay Ferry GTFS](https://gtfs.sanfranciscobayferry.com/gtfs.zip)
([ODC-By 1.0](https://opendatacommons.org/licenses/by/1-0/)) and
[NPS Alcatraz Cruises GTFS](https://www.nps.gov/external-resources/gtfs/alca/alcatraz-cruises-ferry.zip).
Successful sources are cached per Pacific day; missing predictions and schedules
are not extrapolated. No tides are applied to Lake Tahoe or the Palace lagoon.

Optional indoor thermometer: a separate sensor bridge can write JSON to
~/.local/state/bay-area-weather/room.json with a numeric `fahrenheit` and an
ISO 8601 `timestamp` including the UTC offset. Only readings less than 15 minutes
old appear on the week page. No sensor is bundled and board or battery temperatures
are never used as room temperature.

## Update or uninstall

From the original checkout, run `git pull --ff-only` then `./install.sh`. Your preferences, home-network match and optional trip plan are stored separately in `~/.config/bay-area-weather/`.

To uninstall, run the following from a login terminal. These commands leave your configuration, cache and any sensor readings intact.

```bash
systemctl --user disable --now bay-area-weather.service
rm -f "$HOME/.config/systemd/user/bay-area-weather.service"
systemctl --user daemon-reload
rm -r "$HOME/.local/share/bay-area-weather"
```

### Service and troubleshooting

The app runs outside the chat workspace from ~/.local/share/bay-area-weather/.
The user service ~/.config/systemd/user/bay-area-weather.service starts at boot
with the lingering lapis user manager. A deliberate close from the switcher
leaves the app closed until the next service start or reboot. To switch away
without closing it, choose Home instead. The service does not replace Home.

In a regular lapis login terminal:

    systemctl --user status bay-area-weather.service
    systemctl --user restart bay-area-weather.service
    systemctl --user disable --now bay-area-weather.service
    systemctl --user enable --now bay-area-weather.service

If the service does not start, inspect `journalctl --user -u bay-area-weather.service -n 40 --no-pager`. If your shell cannot contact the user manager, use a normal Lapis login terminal. Startup before login depends on user lingering (`loginctl show-user "$(id -un)" -p Linger`).

## Development

To render a preview from the project without opening a second window:

    ./run-bay-area-weather.sh --preview /tmp/bay-area-wallpaper.png

For a static preview of a different scene, add --scene 0 through --scene 19.
Add --photos to use the previous photo backgrounds, or --illustrations for the
earlier monochrome prints. Both legacy modes keep the original seven-day rotation. [Photo credits](photos/CREDITS.md) lists the source
images and their licenses. The service defaults to the living landscapes.

Source changes in the project do not affect the installed copy until the
updated files are deployed to the install directory and the service restarted.

In a Python environment with Pillow and dbus-fast available, run:

    python3 -B -m unittest -q
    python3 -B render_previews.py

The test suite simulates display requests and sensor input. The preview generator writes to [docs/images](docs/images/) using example data; it does not access device hardware, local settings or the network.

## Usage and credits

Lapis owners are welcome to download, install and run this app on their devices. The bundled [Inter typeface](fonts/OFL.txt) and [optional photographs](photos/CREDITS.md) retain their respective licenses. The native illustrations are drawn by the included Python modules. Data providers and schedule sources are credited [above](#motion-and-light); their terms still apply.
