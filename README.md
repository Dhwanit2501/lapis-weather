# Bay Area Weather for Lapis

A living wallpaper for the **400 × 240 monochrome display on Lapis**. Watch rain hit the bay, a cable car crest Nob Hill, or snow drift across Lake Tahoe. The clock stays still as you tilt the scene, and the eight LEDs follow the weather and time of day.

![Animated Golden Gate Bridge in a night storm with rain and a localized lightning strike](docs/images/storm.gif)

[Install on Lapis](#install-on-lapis) · [Screenshots](#screenshots) · [All 89 scenes](#all-89-scenes) · [Controls](#controls) · [Weather Atlas](#weather-atlas) · [Update or uninstall](#update-or-uninstall)

- **89 animated landscapes** across California, California+, India, World and Argentina, plus optional Local art. Browse the gallery, save California favorites or let weather and daylight guide the rotation.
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

Open **Bay Area Weather** in the app switcher (double Back from Home). Leave the device still briefly to calibrate tilt. Swipe left or right to browse, hold **A** for the gallery, or lightly tap the fingerprint sensor for the forecast. **Click** the sensor on the wallpaper to choose a one-minute weather preview.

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

These previews come from the app’s one-bit renderer, with the system toolbar cropped out. They use sample weather, not live readings. The storm above includes a brief lightning strike.

| Panoramic tilt · Golden Gate Bridge | Rolling surf · Half Moon Bay |
| :-- | :-- |
| ![Tilting reveals both approaches to the Golden Gate while the clock stays fixed](docs/images/tilt.gif) | ![A surfer rides a curling wave at Half Moon Bay](docs/images/surf.gif) |
| **India · Taj Mahal** | **World · Iceland** |
| ![Taj Mahal by day with the San Francisco home clock above and Agra time and temperature beside the pin](docs/images/taj-mahal.png) | ![Northern lights over a church and mountains in Iceland](docs/images/northern-lights.png) |
| **Big Sur · rain in 20 min** | **Settings · Units & clock** |
| ![Big Sur at 15:10 with a 20°C reading and a rain countdown](docs/images/countdown.png) | ![Settings page 13 with Celsius and the 24-hour clock selected](docs/images/units-clock.png) |

To use the formats shown above, tap the wallpaper, press **A** and swipe up once from the first setting. The defaults are °F and a 12-hour clock.

<details>
<summary>More California landscapes and app screens</summary>

| Golden Gate Bridge · sun | Lake Tahoe · snow |
| :-- | :-- |
| ![Golden Gate Bridge in sunshine](docs/images/golden-gate.png) | ![Snow over Emerald Bay, Lake Tahoe](docs/images/tahoe.png) |
| **Pacifica · coastal fog** | **Point Reyes · lighthouse at night** |
| ![Fog along the Pacifica cliffs](docs/images/pacifica.png) | ![Point Reyes Lighthouse under a starry sky](docs/images/point-reyes.png) |
| **Cable Car · Nob Hill** | **Yosemite · Tunnel View** |
| ![Cable car passing the hilltop houses](docs/images/cable-car.png) | ![Yosemite Valley in the afternoon](docs/images/yosemite.png) |
| **Weather preview** | **Daily Replay · Monterey** |
| ![Choose one of eight weather previews, with heavy rain selected](docs/images/weather-preview.png) | ![Replay timeline over Monterey with the reconstructed afternoon sky](docs/images/daily-replay.png) |
| **Gallery** | **Hourly forecast · °C and 24-hour time** |
| ![Favorite a scene in the horizontal carousel](docs/images/gallery.png) | ![Six hourly temperatures and rain chances](docs/images/forecast.png) |
| **Weather Atlas** | **Planets & Moon** |
| ![The eight Weather Atlas sections](docs/images/atlas.png) | ![Planet bearings, moonrise, moonset and meteor calendar](docs/images/planetarium.png) |

</details>

## All 89 scenes

Open a collection to see every wallpaper in gallery order. The clock and weather stay visible, just as they do when the scene counter fades.

| Collection | Scenes | Preview |
| :-- | --: | :-- |
| California | 20 | [Golden Gate Bridge to Santa Cruz](docs/images/scenes-california.png) |
| California+ | 16 | [Joshua Tree to Mammoth Lakes](docs/images/scenes-california-plus.png) |
| India | 16 | [Gateway of India to Gir National Park](docs/images/scenes-india.png) |
| World | 22 | [Brooklyn Bridge to the Maldives](docs/images/scenes-world.png) |
| Argentina | 15 | [Obelisco to Esteros del Iberá](docs/images/scenes-argentina.png) |

### The original California collection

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
| Hold A while swiping left/right, then release | Wipe the weather glass without browsing. Moisture returns gradually. |
| Hold the fingerprint sensor | Return to the scheduled scene |
| Hold A for at least 0.65 seconds, then release | Open the landscape gallery |
| Swipe up/down | Cycle clock + weather, weather only, or artwork only |
| Light tap, without clicking | Open the six-hour forecast |
| Two light taps within 340 ms | Toggle wallpaper sound and save the choice |
| Physically click the fingerprint button | Choose a weather preview |

**Gallery:** swipe left/right to browse thumbnails. Swipe up to favorite or
unfavorite the highlighted scene. Press A to apply, or tap to cancel. Favorites
are saved immediately, even if you cancel. You can also tap the wallpaper and
swipe up from any forecast page to open the gallery.

Swipe **down** in the gallery to preview another collection, then press **A**
to apply it. **California** is the default and keeps its own favorites.

- **World:** Brooklyn Bridge, Tower Bridge, Marine Drive, Sabarmati Riverfront, Mount Fuji, Tokyo, the Swiss Alps, Paris’s Eiffel Tower, Venice canals, Sydney Harbour, Iceland’s northern lights, Dubai, Central Park, Big Ben, Kyoto, Santorini, Singapore’s Marina Bay, Norwegian fjords, Hong Kong Harbour, Canadian Rockies, Amsterdam and the Maldives.
- **India:** Gateway of India, Statue of Unity, Ahmedabad Old City, Taj Mahal, Udaipur Lake Palace, the Rann of Kutch, Golden Temple, Varanasi Ghats, Hawa Mahal, Kerala Backwaters, Goa Beaches, Dal Lake, Mumbai Sea Link, Vidhana Soudha, Somnath Temple and Gir National Park.
- **California+:** Joshua Tree, Death Valley, Mount Shasta, Half Moon Bay, Mendocino, Sequoia National Park, Lake Shasta, San Diego, Griffith Observatory, Malibu, Redwood National Park, Carmel-by-the-Sea, San Jose, Oakland Skyline, Berkeley Hills and Mammoth Lakes.
- **Argentina:** Obelisco, Teatro Colón, Puerto Madero, Cataratas del Iguazú, Viñedos de Mendoza, Volcán Lanín, Aconcagua, Las Leñas, Los Cardones (Salta), Glaciar Perito Moreno, Faro de Ushuaia, Península Valdés, Cerro Siete Colores (Purmamarca), Bariloche and Esteros del Iberá.

By default these illustrations use the usual Auto IP, Redwood City or SF reading; Landscape and Hybrid use SF outside the original California collection. **Destination weather** (page 12, off by default) instead requests Open-Meteo conditions for the fixed landmark being displayed, not for thumbnails. It requires no device location. Landscape lighting, weather and the time by the pin follow the destination. The upper clock and forecast, LED weather source and quiet hours stay local. A label of **Home sky** means the destination feed is pending, missing or stale and the illustration is using the usual weather source. Switching away discards the active weather transition, not your California favorites. Generated Local scenes never request another location.

Watch for monsoon spray on Marine Drive, January kites over the Sabarmati, snow and blossom on Fuji, Venetian high water, morning mist at the Taj Mahal, reflections at Udaipur, dust in Dubai or drifting needles in the Sierra. These are weather- and calendar-driven illustrations, not measured tide levels in Venice, aurora alerts or live sightings.

**Local** is opt-in under Settings → Landscapes → Wallpaper collection. With
Auto IP enabled, it uses the existing network estimate outside the Bay Area to
show a nearby featured landmark if available, plus skyline, river and hill
illustrations inspired by the city name. These are not geographic reconstructions.
You can also preview Local in the gallery when away. At home, without Auto IP,
or when no city is available, it returns to California. Only the selected mode
is saved; there is no new lookup, location permission or location history.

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
forward/back or diagonally: the main camera moves up to 28 pixels horizontally
and 19 vertically in each direction. A damped spring eases the camera to rest.
Tilting up reveals more sky, while tilting down reveals more foreground.
Rain and snow move by depth, but impacts, the clock and weather stay fixed. Return to within 3° of the starting
angle to fade the extra details again. A light tap still opens
the forecast. Under Settings → Motion & trips (page 5), turn off Lift to reveal
to keep all details visible, disable tilt or departure LEDs, or choose a 15-, 30-,
45- or 60-minute notice. The sensor is released while hidden or saving battery.

**Weather preview:** click the fingerprint button on a living wallpaper. Swipe
up/down by row or left/right by item, then press **A** or click to play Sunny,
Clear night, Drizzle, Rain, Heavy rain, Thunderstorm, Fog or Snow. The selected
condition runs for 60 seconds on the current landscape. Swipe left/right or press
A to change conditions and restart the countdown. **Tap** to return to live
weather early. Leaving the wallpaper ends the preview. It does not save changes
or override mute, quiet hours, battery saver or the two volume settings.
The original eight-step, ten-seconds-per-condition tour remains available via
`--demo` or SIGUSR1.

Two extra on-device rain comparisons are available while the living wallpaper
is visible. In a Lapis login terminal, use `systemctl --user kill --kill-whom=main --signal=USR2 bay-area-weather.service` for drizzle, light and heavy rain,
or `systemctl --user kill --kill-whom=main --signal=RTMIN+2 bay-area-weather.service` for the uniform vs. varied foreground drop test. Each stage lasts 20 seconds. Swipe to compare or tap to return to live weather. These simulations never replace the live readings or save a setting.

### Wallpaper sound (optional)

Sound starts **off**. Double-tap the fingerprint sensor on the living wallpaper
to turn it on or off. A short message confirms the change; a single tap opens
the forecast immediately. A second tap within 340 ms closes the forecast and
toggles sound. Other menus and demos keep their normal gestures. For the full controls, tap the wallpaper,
press A for settings, then hold A and release to jump to **Sound** (page 8).
Press A to toggle sound. Swipe up/down to select a row, left to increase or
right to decrease. Each volume adjusts independently from 0–100% in steps of
5. Setting one to zero mutes only that category. Both inherit the former shared
volume on upgrade (20% on a new installation). Neither changes system volume.

- **Wallpaper sounds** are specific to the scene: surf at Pacifica, creeks and
  leaves at Muir Woods, birds, crickets, traffic, bells and trains.
- **Weather sounds** include recorded rain and impacts, wind, runoff, snow,
  thunder and coastal fog signals. Fog itself adds no artificial hiss.
- **Weather takes priority.** Rain stops bird calls and insects, including
  ones already playing. Light rain leaves some water and city ambience;
  heavier rain masks more of it. Thunderstorms, heavy precipitation or wind
  at 45 km/h or above fade out the landscape. Fog and snow soften it. The
  landscape returns over 30 seconds after a live shower, with scattered drips
  for the first 24 seconds. Birds and crickets wait for at least 36 seconds of
  settled weather. More rain restarts recovery; a gust or fog delays wildlife.
  This follows the illustrated conditions even if the Weather slider is zero:
  muting thunder does not make the birds start singing in a storm.

- **Nature** combines weather with waves, creeks, waterfalls, leaves and
  occasional birds or nighttime insects. **Immersive** adds traffic, bells and
  trains where appropriate. **Weather only** omits nature and city sounds.
  **Rain only** omits wind, thunder and the landscape layers.
- **Sound details** (page 9) selects a preset and lets you switch its four
  components on or off. Changing presets leaves both volumes alone.
  **Quiet hours** follows the existing bedtime
  start and end hours (22:00–07:00 by default, local clock), independently of
  LED dimming. Turn Quiet hours off to play at night. Equal hours disable it.
- With sound on, physically **click** the fingerprint button on page 8 or 9 for
  a one-minute sound tour: drizzle, heavy rain, thunderstorm, surf, forest and
  summer night. It respects the selected mix, quiet hours and battery saver;
  use Nature or Immersive for all six. Swipe to change scenes; tap to exit.
- Audio stops in menus, when hidden, when muted, or during battery saving.
  Rain impacts and lightning follow confirmed screen frames; illustrative
  thunder arrives 0.5–1.5, 2–4 or 5–9 seconds after a nearby, middle or
  distant flash. These are not observed strikes or measured distances.
- [20 local audio files](sounds/CREDITS.md) include real surf, streams, falls,
  leaves, crickets, bird and gull phrases, and three thunder rolls. Drizzle,
  steady rain and downpours blend without changing playback speed. Urban views
  keep the 151-second steady rain bed; forests, coasts/lakes and open country
  add foliage, pond or grass texture. Nine short splashes follow visible impacts.
  Wind and runoff recede during rain; rain softens before each thunder roll.
- Dawn has more calls, afternoons longer pauses and late nights quieter beds.
  Foreground calls take turns; a still scene can be silent. These are illustrative
  soundscapes, not live microphones or claims about local wildlife.
- A separate worker mixes the recordings and synthesized effects offline, sending mono PCM
  through libpulse-simple to the selected Lapis PipeWire output. It never uses
  the microphone or receives location identifiers from Auto IP. There is no
  audio streaming, runtime sample download or music. If playback fails,
  the wallpaper keeps running. The original photo and illustration modes stay silent.

**Settings:** tap the wallpaper, then press A. Swipe up/down to select across
thirteen sections; A or horizontal swipes change a value. Tap to close. Settings
save at ~/.config/bay-area-weather/settings.json. Old hourly, mountain, dimming
and seasonal choices are preserved.

- Rotation: daily, hourly, 15 or 5 minutes. Shuffle deals each scene once per
  cycle. Favorites only requires at least one favorite. The default is the
  original ordered daily rotation. A manual override resets at the next boundary.
- **Living scenes (page 10):**
  - **Smart rotation** (off by default) favors foggy bridges, city streets in rain, coastal sunsets, mountain nights and other matches at the selected rotation interval. It uses the current reading, not a weather preview. A manual choice still lasts until the next boundary. Shuffle applies within a matching shortlist; scenes can repeat before the whole collection has appeared. If no suitable favorite or forecast is available, normal scheduling applies.
  - **Weather hints** adds one short line only for a useful forecast: approaching rain or snow, an easing shower, clearing, gusts, a temperature swing, a dry spell after rain, or an imminent sunrise or sunset. Rain and snow get a countdown for the next two hours (“Rain in 20 min”, “Rain in 1 hr 30 min”), then a local time (“Rain at 9 PM”) up to 12 hours ahead. Five-minute estimates refer to the start of a 15-minute Open-Meteo forecast window, not radar detections. “Within” refers to a window already in progress. Hourly-only forecasts use whole hours or a clock time, never a minute countdown.
  - **Rare moments** enables occasional illustrated wildlife, flights, sailings, shooting stars, waterfall rainbows and holiday fireworks. These do not indicate real sightings or trigger new audio or LED cues.
  - **Seasonal scenery** changes vegetation, hills, vineyards, beaches and waterfall spray on the original California plates. Landscape memory incorporates recent modeled rain when available. Holiday decorations have their own switch.
- **Depth & sky (page 11):** turn Panoramic tilt, Water motion, Cloud depth and Sky events on or off separately. Panoramic tilt builds on Tilt parallax and Lift to reveal. Look to either side of the Golden Gate for Marin’s tunnel road or the skyline beyond Alcatraz. Each side has its own drawing, with bridge approaches, roads, ridges and vineyard rows continuing past the original frame. Clouds move across the whole view while the clock stays put. Turn Panoramic tilt off for the original short travel.
- **Lens & replay (page 12):** switch cinematic transitions, glass, weather typography, destination weather and daily replay independently. From the first setting swipe up three times to reach Daily replay. Both replay and destination weather are opt-in.
  - **Daily replay:** press A to start collecting current reports. After two distinct reports (normally about ten minutes), physically click the sensor on that row to watch a silent 36-second replay on the chosen landscape. Tap to exit. Playback never drives the LEDs or changes the forecast. The first and last report times show the coverage. Sky motion is interpolated between readings. Long gaps are cut, not filled with invented reports. This is a reconstruction from the clock station’s current-condition feed, not a camera recording, forecast scrubber or log of destination visits. Only the current local day and station are retained in RAM. Switching stations, disabling replay or restarting erases the readings; no backfill or file is created.
  - **Weather glass:** lean the device to deflect sliding drops. Hold A, swipe the fingerprint sensor sideways and release A to clear beads, mist and frost. This does not remove landscape rain or change its LEDs. **Weather typography** adds small shadows, moonlit edges, snow and drips around the clock and temperature without moving the lettering.
- In the original California collection, heavy rain runs down glass and spills from gutters, puddles reflect moving lights and slowly dry, wind bends foliage, and snow collects on branches, roofs and bridge cables. Look for cold-morning breath, smoke, hot-road shimmer and headlights in fog. Streets follow weekday and weekend routines; rain brings out umbrellas. These are illustrations, not traffic reports or measured snow depths.
- Landscapes (page 7): choose
  a collection, or toggle Moving shadows, Layered fog and Weather transitions.
- Living weather (page 6): Weather source cycles through Home, Landscape, Hybrid, Redwood City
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
- **Units & clock (page 13; swipe up from the first setting):** show temperatures in
  **°F** or **°C** and times in **12-hour** or **24-hour** format. The defaults are
  °F and 12-hour. Compact timestamps on tide gauges, field notes, destination pins, the replay timeline and the quiet-hours summary remain 24-hour. Switching units changes the display, not weather thresholds. Celsius readings are rounded from the available Fahrenheit values.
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

Scene changes can follow a passing train, a flock, the ocean, rain, fog or clouds.
A swipe starts moving the current landscape while a worker prepares the next one.
Swiping again changes the destination without queuing intermediate scenes.
The scenery moves beneath the clock, glass and falling rain, before the final
one-bit screen is applied. Turning off Cinematic transitions restores the short
slide. Live weather transitions dissolve. Wind affects clouds,
rain, whitecaps and tree crowns. Live rain uses modeled precipitation in mm/h
and the east-west wind component, with smooth changes between forecast updates.
Gusts, bursts, individual drops and splashes are illustrative. The same landing
coordinates and times drive the foreground and LED strip. Blue pulses shift
from misty morning to indigo at night; occasional spray reaches only the two
immediate neighbors. Live rain and weather demos use mixed drop sizes:
fine drops fall more slowly with a faint pulse, while larger drops fall faster
and give a longer blue glow.

Rain beads run down suspension cables and drip from roof edges. Ripples follow
exposed water and the nearest redwoods shelter parts of the path. During storms,
lightning ranges from a glow inside a cloud to partly obscured forks and a
sharp foreground bolt. Reflections follow the flash on water and wet pavement.
The distance is illustrative, not a lightning detector. The strip retains the
same golden strike cues and blue impact pulses.

A near-term rain forecast can thicken the clouds without changing the current
conditions. When reports change, rain builds over about 12 seconds or tapers
into drizzle, then the clouds break. Watch for a faint monochrome arc after a
low-sun shower. The forecast and temperature never come from the animation.
Cloud banks evolve at different altitudes, filtering the moon and projecting light through gaps. Fog moves at different speeds around ridges, bridge decks and street traffic. On exposed coasts, swells advance toward the beach, steepen and leave streaks of foam. Reef spray follows the incoming crest. Fresh buoy readings guide the period, direction and strength where available; elsewhere the motion is illustrative. The sheltered Bay retains smaller ripples and ferry wakes. Watch for rain rings, calm-water reflections and mist below the falls. These are visual approximations, not a surf or navigation forecast.
Daylight shifts across facades, roads and forest clearings; after dark, watch
for changing window lights, aircraft and moonlight on the water.

Street reflections build up with wetness, shimmer under impacts and dry down
after a shower. Trees and roof edges continue to drip. Poor visibility
and air quality soften the distance. Watch for whales at Pacifica, mule deer
and an eagle in Yosemite, a morning delivery truck at the Painted Ladies,
weekday bridge traffic and fewer lit windows late at night. These are animated
illustrations, not wildlife sightings or live traffic reports.

The night sky uses a local astronomical approximation for stars, lunar visibility
and phase, meteor shower seasons and visible eclipses. The sky is compressed to
fit the artwork. Meteor streaks are illustrative, not individual predictions. Sky events add glints at planetary conjunctions, a Milky Way band gated by darkness and moonlight, longer trails at meteor peaks, enlarged near-perigee moons, eclipse shading and twilight passes of the ISS using public [CelesTrak](https://celestrak.org/NORAD/elements/) station elements. Only the fixed catalog identifier or stations group is requested, never observer coordinates. Passes are approximate, not an observing schedule. Missing or stale orbital data suppresses the ISS while the rest of the sky works offline.

| Current weather | Light strip |
| --- | --- |
| Sunny | Peach dawn, golden morning, yellow-gold afternoon, pink-orange sunset, violet twilight |
| Partly cloudy | Softer time-of-day gradients with drifting brightness |
| Clear at night | Indigo |
| Overcast / fog | Slate blue / drifting mist |
| Drizzle, rain, or showers | Each larger drop produces a soft blue pulse that fades in place. The living wallpaper times them to frames confirmed by the display. |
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
melting, dew and fallen leaves are modeled or illustrated. Up to 28 days of hourly weather at the fixed California sites feed slow green-up, dry hills, shaded puddles, accumulated wind debris, snowmelt and runoff. Field notes retains the seven-bin rain chart. Shoreline stains use recent valid observed high water, not future tides. Site history and observations are cached in ~/.cache/bay-area-weather/terrain/.
Sky scores and air trends reuse hourly weather and CAMS forecasts. Apart from ISS orbital elements, astronomy runs offline. The California sites use fixed public coordinates; no account or GPS needed.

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

Lapis owners are welcome to download, install and run this app on their devices. The bundled [Inter typeface](fonts/OFL.txt), [optional photographs](photos/CREDITS.md) and [field recordings](sounds/CREDITS.md) retain their respective terms. In particular, the drizzle recording by klankbeeld is CC BY 4.0. The native illustrations are drawn by the included Python modules. Data providers and schedule sources are credited [above](#motion-and-light); their terms still apply.
