# Solplanet Local

![Solplanet Local](custom_components/solplanet_local/brand/logo.png)

Unofficial, read-only local Home Assistant integration for compatible Solplanet inverters. No cloud account, device writes or helpers. [Polski](#polski).

[![Open in Home Assistant Marketplace](https://my.home-assistant.io/badges/marketplace_repository.svg)](https://my.home-assistant.io/redirect/marketplace_repository/?owner=novygh&repository=solplanet-local&category=integration)

## Compatibility

- Tested on Home Assistant OS / Core 2026.11.3 with an ASW06kH-T2, M11 Ethernet dongle (HTTP port 8484), and optional EASTRON SDM630 Modbus V2 meter.
- Other models, single-phase variants and additional PV inputs have protocol fixture coverage only; compatibility is not guaranteed. One inverter per dongle, no battery control, no cloud or firmware management.
- Meter scaling follows the documented protocol reference and has not been independently calibrated. MariaDB is optional; the integration does not directly access the database.

## Install

**[Step-by-step installation, configuration and Energy dashboard guide](docs/INSTALLATION.md#english)** · **[Pełna instrukcja po polsku](docs/INSTALLATION.md#polski)**

Use Marketplace (Home Assistant 2026.11 or later): add `novygh/solplanet-local` as a custom integration repository and install. The repository must be public and published before this works. Alternatively copy `custom_components/solplanet_local` to your HA configuration directory under `custom_components/`, restart Core, then add **Solplanet Local** in Settings → Devices & services → Add integration. Enter the dongle's local IPv4 address. Match the HA timezone to the device clock.

For an existing Solplanet Local installation, update in place. Do not remove and re-add the config entry or delete its `.storage/solplanet_local.*` counter files. Existing unique IDs and entity IDs are retained. For a different existing data source, do not change the Energy dashboard or delete old entities until the [migration guide](docs/MIGRATION.md) has been followed.

## Features and settings

| Setting | Default | Description |
|---|---:|---|
| Adaptive polling | On | Fast during daylight or nonzero power; slower at night with zero power |
| Fast PV | 10 s | 10, 15, 20, 30 or 60 s |
| Night PV | 60 s | 60, 90 or 120 s |
| Grid meter | On | Optional compatible local meter |
| Meter polling | 60 s | 10, 15, 20, 30 or 60 s |
| Meter power limit | 0 W | Disabled by default; set only from actual grid connection capacity |

Power and lifetime energy have power/energy units and state classes suitable for Recorder. Use the lifetime PV total for solar production in the Energy dashboard. Import/export lifetime totals are optional. Daily meter and additional MPPT sensors are disabled by default. Names and legacy-compatible entity keys are described in [entities](docs/ENTITIES.md).

A persistent independent guard protects inverter and meter totals. One 0.1 kWh downward correction of the inverter total or same-day daily counter is held at the last accepted maximum; the published value can temporarily exceed raw API data by 0.1 kWh. A larger anomalous decrease isolates the affected counter. Raw data remain available in diagnostics. A daily reset is allowed on the next device date. No history is rewritten. Positive-jump protection uses a conservative nameplate bound for PV and is optional for the meter. See [technical notes](docs/TECHNICAL.md).

## Optional future development

A general-purpose migration wizard is an optional community contribution, not a promised feature or release requirement. The [reference migration case study and TODO](docs/MIGRATION.md) document the tested approach and its limits. Contributions are welcome.

## Support and privacy

Report issues with model, HA version and redacted diagnostics. Diagnostic reports do not deliberately include the host or serial, but do include timestamps, production and grid measurements, and firmware fields. Review before sharing. Do not post tokens, full HA backups, registry files or raw device URLs. This is an independent integration, not endorsed by Solplanet. See [LICENSE](LICENSE) and [acknowledgements](docs/ACKNOWLEDGEMENTS.md).

## Polski

**[Instrukcja krok po kroku: instalacja, konfiguracja i panel Energia](docs/INSTALLATION.md#polski)**

Nieoficjalna, lokalna integracja Solplanet dla Home Assistanta. Odczyt HTTP w sieci lokalnej, bez konta w chmurze, zapisu do falownika i helperów. Potwierdzony zestaw: ASW06kH-T2, M11 Ethernet, opcjonalny EASTRON SDM630 Modbus V2, HA 2026.11.3. Inne modele i firmware wymagają testów. Nie obsługujemy sterowania baterią ani aktualizacji firmware.

**Instalacja:** w Marketplace dodaj repozytorium `novygh/solplanet-local` jako integrację niestandardową po publikacji. Alternatywnie skopiuj katalog `custom_components/solplanet_local` do konfiguracji HA, uruchom ponownie Core i dodaj integrację w GUI, podając lokalny IPv4. Strefa czasowa HA musi odpowiadać zegarowi falownika. Aktualizację istniejącej integracji wykonuj w miejscu, bez usuwania wpisu i plików ochronnych `.storage/solplanet_local.*`.

Domyślnie falownik odpytywany jest co 10 s w dzień i przy niezerowej mocy, co 60 s w nocy przy zerowej mocy. Miernik co 60 s. Opcje dostępne w GUI. Limit mocy miernika domyślnie 0 (wyłączony). Nie ustawiaj go na podstawie mocy falownika.

Drobna korekta licznika PV o 0,1 kWh nie powoduje spadku publikowanej wartości. Większy spadek izoluje licznik, nie zatrzymując prawidłowych pomiarów mocy. Wskazanie może przejściowo różnić się o 0,1 kWh od API. Reset dzienny odbywa się wraz ze zmianą daty urządzenia. Integracja nie poprawia historycznych wpisów Recorder.

**Migracja:** nie usuwaj starego źródła ani nie zmieniaj Energy Dashboard bez kopii zapasowej, audytu i sprawdzenia fizycznej tożsamości pomiarów. Automatyczna migracja dowolnych instalacji nie jest udostępniona. [Procedura i ograniczenia](docs/MIGRATION.md).

**Opcjonalne TODO:** uniwersalny kreator migracji pozostaje możliwym kierunkiem rozwoju społeczności, bez deklaracji terminu lub kolejnej wersji. [Opis sprawdzonego procesu i ograniczeń](docs/MIGRATION.md).

**Diagnostyka:** przed publikacją usuń ewentualne dane prywatne. Nie wysyłaj kopii HA, rejestru encji ani tokenów. Dane diagnostyczne zawierają pomiary energii i znaczniki czasu, nawet jeśli adres i numer seryjny są pomijane.
