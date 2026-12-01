# Installation and setup / Instalacja i konfiguracja

[English](#english) · [Polski](#polski)

## English

### 1. Before installing

- Home Assistant Core 2026.11.3 or later (minimum supported version in this release).
- A compatible Solplanet inverter and a local dongle reachable from Home Assistant over HTTP port 8484. The tested combination is ASW06kH-T2 with an M11 Ethernet dongle; the EASTRON SDM630 Modbus V2 meter is optional.
- Find the dongle's local IPv4 address in your router's DHCP client list. A DHCP reservation is recommended to keep that address stable. Do not expose port 8484 to the Internet.
- Match the Home Assistant timezone to the device clock.
- If an existing integration or REST sensors supply your energy dashboard, first read [Migration](MIGRATION.md). Do not remove them to make room for this integration.

### 2. Install

**Marketplace (custom repository):** open Home Assistant Marketplace, add the GitHub repository `https://github.com/novygh/solplanet-local` as a custom integration repository and install Solplanet Local once a downloadable release is available. Restart Home Assistant Core when requested. This is not a claim that the project is already listed in the default Marketplace catalog.

**Manual alternative:** download the source archive of the intended release and extract it. Copy the whole `custom_components/solplanet_local` directory into your Home Assistant configuration directory, under `custom_components/`. Verify that the result contains `custom_components/solplanet_local/manifest.json`, with no extra nested directory. Check the HA configuration and restart Core. Do not copy the repository's tests or tools into the integration directory.

### 3. Add the integration

In Home Assistant, go to **Settings → Devices & services → Add integration**, search for **Solplanet Local**, and enter only the dongle's local IPv4 address (not an HTTP URL, serial number or port). The integration detects and verifies one inverter. No Solplanet cloud account or token is needed. A second inverter behind the same dongle is not supported.

Open the created integration and check that power, lifetime PV energy, daily energy and the available voltage/current measurements have reasonable values. At night, zero power is normal. If a compatible grid meter is detected, grid import, export and signed power readings are also available. Compare the meter's direction and energy scaling with the physical device before using them for energy accounting.

### 4. Set options

Open the integration's configuration/options dialog. Recommended starting values:

| Option | Default |
|---|---:|
| Adaptive polling | On |
| Fast PV interval | 10 s |
| Night PV interval | 60 s |
| Grid meter reading | On |
| Meter interval | 60 s |
| Maximum grid connection power | 0 W |

Disable meter reading if you do not have a supported meter or do not need its data. A meter power limit of zero disables the positive-jump limit for the meter; configure a nonzero value only when you know the actual grid connection limit. Do not use the inverter nameplate power as a substitute. Saving options reloads this integration, not the entire Home Assistant system.

### 5. Configure the Energy dashboard (new installations)

In Home Assistant's Energy configuration, assign the lifetime PV energy sensor (suffix `falownik_suma`, kWh) to solar production. Do not use instantaneous power or the daily energy counter in place of lifetime energy.

If you have verified a compatible meter, assign `grid_import_total` to grid consumption and `grid_export_total` to return to grid. If you already have reliable import/export sources, keep them. Do not register two sources measuring the same flow or combine the meter and utility readings blindly. A signed instantaneous grid power sensor is not a cumulative energy source.

See [Entity contract](ENTITIES.md) for units and entity IDs. New installations normally use the `sensor.solplanet_local_` prefix; check the actual IDs in your own system. For an existing Energy dashboard, follow [Migration](MIGRATION.md) instead of simply replacing sensors. Recorder builds statistics over time, so new sensors may not appear in all dashboard views immediately.

### 6. Updates and troubleshooting

Back up Home Assistant and the actual Recorder database before changing an existing installation. Update in place; do not remove and re-add the integration or delete its persistent counter files. The integration does not rewrite historical energy records.

If connection fails, check LAN routing, the dongle address, port 8484 and whether the firmware supports the local API. If the meter is missing, verify compatibility and its option, then reload the integration. If a counter is unavailable or held, inspect diagnostics rather than resetting it. See [Technical notes](TECHNICAL.md).

To report a problem, download the integration diagnostics from its Home Assistant entry, review them for private information and attach only the relevant redacted data to a [GitHub issue](https://github.com/novygh/solplanet-local/issues). Include the inverter model, dongle model, HA version and integration version. Never publish credentials, full backups, registry files or raw device URLs.

## Polski

### 1. Przygotowanie

- Home Assistant Core co najmniej 2026.11.3.
- Kompatybilny falownik Solplanet i moduł komunikacyjny dostępny z HA w sieci lokalnej przez HTTP na porcie 8484. Przetestowano ASW06kH-T2 z M11 Ethernet oraz opcjonalnym licznikiem EASTRON SDM630 Modbus V2.
- Ustal adres IPv4 modułu w tabeli klientów DHCP routera. Zalecana jest rezerwacja DHCP. Nie udostępniaj portu 8484 w Internecie.
- Strefa czasowa HA powinna odpowiadać zegarowi falownika.
- Jeżeli istniejące sensory zasilają panel Energia, najpierw przeczytaj [instrukcję migracji](MIGRATION.md). Nie usuwaj starego źródła.

### 2. Instalacja

**Marketplace (repozytorium niestandardowe):** otwórz Marketplace w Home Assistant, dodaj adres `https://github.com/novygh/solplanet-local` jako repozytorium niestandardowej integracji i zainstaluj Solplanet Local, gdy będzie dostępne wydanie do pobrania. Jeśli HA poprosi o restart Core, wykonaj go. Nie oznacza to jeszcze obecności projektu w domyślnym katalogu Marketplace.

**Alternatywnie ręcznie:** pobierz archiwum źródeł wybranego wydania i rozpakuj je. Skopiuj cały katalog `custom_components/solplanet_local` do katalogu konfiguracji HA, zachowując ścieżkę `custom_components/solplanet_local/manifest.json`. Nie twórz dodatkowego poziomu katalogów i nie kopiuj testów ani narzędzi do katalogu integracji. Sprawdź konfigurację HA i uruchom ponownie Core.

### 3. Dodanie integracji

Wybierz **Ustawienia → Urządzenia oraz usługi → Dodaj integrację**, wyszukaj **Solplanet Local** i podaj wyłącznie lokalny adres IPv4 modułu komunikacyjnego. Nie wpisuj adresu URL, numeru seryjnego ani portu. Integracja identyfikuje i sprawdza pojedynczy falownik. Nie potrzebujesz konta Solplanet ani tokenu.

Po dodaniu sprawdź bieżącą moc, energię całkowitą i dzienną oraz dostępne pomiary napięcia i prądu. W nocy moc 0 W jest normalna. Jeśli wykryto kompatybilny licznik sieciowy, dostępne są również import, eksport i moc sieciowa. Przed rozliczaniem energii porównaj kierunek i skalowanie odczytów z rzeczywistym licznikiem.

### 4. Ustawienia integracji

Otwórz opcje skonfigurowanej integracji.

| Opcja | Domyślnie |
|---|---:|
| Adaptacyjne odpytywanie PV | Włączone |
| Szybki interwał PV | 10 s |
| Nocny interwał PV | 60 s |
| Odczyt licznika sieciowego | Włączony |
| Interwał licznika | 60 s |
| Maksymalna moc przyłącza | 0 W |

Wyłącz odczyt licznika, jeśli nie masz kompatybilnego urządzenia lub nie potrzebujesz jego danych. Wartość 0 W oznacza wyłączenie kontroli dodatnich skoków licznika sieciowego. Inny limit ustaw tylko na podstawie rzeczywistej mocy przyłącza, nie mocy znamionowej falownika. Zapis opcji przeładowuje jedynie tę integrację.

### 5. Panel Energia — nowe instalacje

W konfiguracji panelu Energia jako źródło produkcji słonecznej wybierz sensor energii całkowitej PV (końcówka `falownik_suma`, kWh). Nie zastępuj go mocą chwilową ani licznikiem dziennym.

Jeśli masz zweryfikowany licznik sieciowy, możesz przypisać `grid_import_total` do poboru z sieci, a `grid_export_total` do oddawania energii. Jeżeli istnieją już wiarygodne źródła tych pomiarów, pozostaw je. Nie dodawaj dwóch źródeł mierzących tę samą energię. Moc sieciowa nie jest licznikiem energii.

Lista encji i jednostek: [ENTITIES.md](ENTITIES.md). Nowe instalacje zazwyczaj używają prefiksu `sensor.solplanet_local_`. Sprawdź rzeczywiste identyfikatory w swoim HA. W przypadku istniejącego panelu Energia postępuj zgodnie z [procedurą migracji](MIGRATION.md). Recorder potrzebuje czasu na wygenerowanie pierwszych statystyk.

### 6. Aktualizacje i rozwiązywanie problemów

Przed zmianami wykonaj kopię HA oraz faktycznie używanej bazy Recorder. Aktualizuj integrację w miejscu, bez usuwania jej wpisu i trwałych plików ochrony liczników. Integracja nie przepisuje historii energii.

Jeżeli połączenie nie działa, sprawdź dostęp z HA do sieci lokalnej, adres modułu, port 8484 i zgodność firmware. Przy braku licznika sprawdź jego zgodność oraz opcję odczytu, następnie przeładuj integrację. Przy niedostępnym lub zatrzymanym liczniku sprawdź diagnostykę, nie resetuj zabezpieczeń. Więcej informacji w [dokumentacji technicznej](TECHNICAL.md).

Zgłoszenia: pobierz diagnostykę z wpisu integracji w HA, sprawdź i usuń dane prywatne, a następnie załącz potrzebne informacje w [GitHub Issues](https://github.com/novygh/solplanet-local/issues). Podaj model falownika, modułu, wersję HA i wersję integracji. Nie publikuj tokenów, pełnych kopii zapasowych, rejestru encji ani surowych adresów URL urządzenia.
