# Technical notes / Informacje techniczne

Read-only local HTTP (8484): discovery `GET /getdev.cgi?device=2`, inverter readings `GET /getdevdata.cgi?device=2&sn=...`, optional meter discovery and data `device=3`. Request serialization, 10 s HTTP timeout, bounded response body, no redirects. A single supported inverter per dongle is required. No cloud calls in the integration runtime.

The inverter and meter have independent coordinators, error handling and counter baselines. Polling is adaptive using daylight window (30 minutes before sunrise to 30 minutes after sunset) and reported power; on uncertainty use fast polling. Error backoff is bounded to 300 s. Meter discovery is attempted on setup; reload the entry after fixing a missing endpoint. Strict freshness and channel checks may reject unsupported firmware. Device time is assumed to match the HA timezone; no clock changes are made.

Counter guard: persistent JSON per entry and source in `.storage/solplanet_local.<entry_id>.inverter` and `.meter`. Changed baselines are stored atomically before publication. Keep the files on updates and backup them. Stale or corrupt baseline data is not silently discarded. Inverter `eto` and same-day `etd` allow one raw 0.1 kWh downward tick by holding the old maximum. The tolerance cannot ratchet down. Larger drops and implausible positive increases are isolated per counter. Meter counters have separate protection; meter positive-jump checks require an explicit grid connection power limit, default disabled. A new device date allows daily reset. A replaced meter/inverter or genuinely reset lifetime counter requires manual assessment; never delete the baseline just to clear an alarm.

## Troubleshooting / Rozwiązywanie problemów

- Cannot connect: verify private IPv4, port 8484, LAN access, compatible firmware and device clock. Do not expose port 8484 to the internet.
- Missing meter: verify discovery support, enable meter option and reload once.
- Guard hold: compare raw/published counters; one-tick downward correction is expected to clear on catch-up or daily reset. Do not force a reset.
- Counter unavailable: inspect diagnostic reason; larger jumps and drops are intentionally rejected. Other valid readings should remain available.
- Diagnostics report runtime counts since setup, not lifetime uptime; restarting or reloading resets those counts. The report contains measurements and device times, not deliberately the IP or serial.

PL: błędy transportu powodują ograniczone ponawianie prób. Liczniki są chronione niezależnie; większy spadek izoluje wadliwy pomiar. Nie kasuj ochrony licznika ani statystyk w celu usunięcia błędu. Aktualizacja nie wymaga helperów i nie zapisuje nic do falownika.
