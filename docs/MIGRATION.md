# Migration / Migracja

The integration can coexist with an existing source. Do not run both at aggressive intervals for extended periods. A reference migration of 15 REST/template entities was verified with real HA 2026.11.3 and MariaDB in an isolated laboratory, then applied successfully to a matching production installation. The public integration does **not** implement a universal automated migration.

1. Take a verified full backup, including the actual Recorder database. External databases require their own backup. Keep rollback files offline and private.
2. Add Solplanet Local without changing old entities or the Energy dashboard. Compare matching physical measurements, units, classes and simultaneous cumulative readings. Never infer identity from names alone.
3. Confirm new IDs do not already own history/statistics. Review all automations, templates, device references, dashboards and Recorder filters. Existing registry-based device triggers may need separate attention. Protect dependent numeric templates from unavailable inputs.
4. Plan release of the original entity IDs and assignment of new owners with HA-supported APIs. Do not rename the old production IDs to temporary names: Recorder may move their history. Do not delete statistics to resolve a collision. A migration on another profile is not certified by the reference result.
5. Verify historical values, new five-minute and hourly statistics, cumulative continuity and dashboard/automation behavior. If anything is wrong, stop and use the pre-planned rollback; do not reverse live renames or reset counters blindly.

Read-only audit for HAOS terminal environments: create a private JSON object mapping existing entity IDs to Solplanet Local entity IDs, and execute `python3 tools/generic_migration.py mapping.json` from an extracted repository. The audit never applies changes; administrative access and Supervisor API availability are required. The report can contain entity IDs and measurements. Do not upload it without review.

## Polski

Migracja referencyjna została sprawdzona na izolowanym HA z MariaDB, a następnie przeprowadzona na zgodnej instalacji produkcyjnej. Nie jest to dowód bezpieczeństwa automatycznej migracji dowolnego systemu. Zachowaj pełną kopię wraz z rzeczywistą bazą Recorder. Porównaj źródła, sprawdź jednostki, klasy i historię nowych ID, automatyzacje oraz szablony. Nie zmieniaj starych ID na tymczasowe, ponieważ Recorder może przenieść metadane. Nie kasuj statystyk. Audyt `tools/generic_migration.py` tylko czyta dane. Operacja przejęcia i rollback wymagają osobnego planu dostosowanego do konkretnego HA.


## Reference case study — development notes, not an executable recipe

The reference installation originally used five REST entities and ten template entities for a single inverter. Only the existing PV power and lifetime energy IDs were included in the relevant Recorder allowlist. Two other energy templates depended on the old source.

1. Run Solplanet Local alongside the existing source under separate entity IDs. Compare all 15 measurements, matching timestamps, units and cumulative readings. Observe day/night polling, evening counter corrections and daily reset.
2. Test handover and rollback on isolated real Home Assistant Core 2026.11.3 / MariaDB 11.4.14 with synthetic readings. Verify history and statistics metadata IDs, real five-minute and hourly statistics, and independent counter fault isolation. [Laboratory result](https://github.com/novygh/solplanet-local/actions/runs/46604956113).
3. Audit the live registry, Recorder history, metadata and dependencies. Require matching counters without active holds or rejections. Create a full backup including MariaDB and a separate rollback snapshot.
4. Stage only the two relevant YAML files, remove replaced definitions and add availability guards to dependent energy templates. Preserve the Recorder allowlist and original production IDs.
5. Perform controlled Core stop, configuration check and start. Release ten obsolete template registry entries and assign all fifteen original IDs using the HA entity registry lifecycle, without direct Recorder database writes.
6. Verify all fifteen owners, frozen historical statistics, live measurements, dependent templates and subsequent statistics. Retain the rollback snapshot outside active configuration.

Production handover succeeded and the audited historical hourly values remained unchanged. The follow-up sample showed consistent cumulative changes without a Recorder sum reset. The exact handover timestamp was not correlated with a complete subsequent production hourly interval in the available evidence. Production rollback was not needed; rollback was demonstrated in the isolated laboratory. The full backup included MariaDB, but complete restoration on separate HAOS hardware was not tested.

The original deployment scripts were configuration-specific and are not distributed as a supported general-purpose migrator. This case study intentionally omits private configuration, device identifiers, backups and credentials. It is a design reference, not a command sequence to copy onto another installation.

## Studium przypadku migracji referencyjnej

Instalacja referencyjna korzystała z pięciu encji REST i dziesięciu encji szablonowych. Lista Recorder obejmowała moc PV i całkowitą energię PV. Dwa dodatkowe szablony energii zależały od starego źródła.

1. Równoległe uruchomienie integracji, porównanie 15 pomiarów, jednostek, znaczników czasu i liczników; obserwacja korekt wieczornych, resetu dziennego i odpytywania.
2. Migracja i rollback w izolowanym HA 2026.11.3 z MariaDB 11.4.14; kontrola historii, metadanych i rzeczywistych statystyk pięciominutowych oraz godzinowych. [Wynik laboratorium](https://github.com/novygh/solplanet-local/actions/runs/46604956113).
3. Audyt produkcji, zgodność liczników bez aktywnych blokad, pełna kopia wraz z MariaDB i osobny zapis stanu do rollbacku.
4. Przygotowanie dwóch plików YAML, zabezpieczenie zależnych szablonów przed niedostępnymi wartościami, zachowanie identyfikatorów i listy Recorder.
5. Kontrolowane zatrzymanie Core, sprawdzenie konfiguracji i uruchomienie. Zwolnienie 10 wpisów starych szablonów oraz przejęcie 15 identyfikatorów przez rejestr encji HA. Bez bezpośredniego zapisu do bazy Recorder.
6. Kontrola właścicieli encji, zachowanych statystyk historycznych, bieżących pomiarów i szablonów. Archiwizacja kopii migracyjnej poza aktywną konfiguracją.

Przejęcie produkcyjne zakończyło się pomyślnie, a sprawdzona historia pozostała niezmieniona. Kolejne próbki wykazywały ciągłość sumy Recorder; nie skorelowano jednak dokładnego czasu przejęcia z pełną następną godziną produkcyjną. Rollback był sprawdzony laboratoryjnie, nie był potrzebny na instalacji produkcyjnej. Pełne odtworzenie kopii na osobnym HAOS nie zostało przetestowane.

Skrypty wdrożeniowe były dedykowane tej konfiguracji. Nie są udostępniane jako uniwersalny migrator. Opis pomija prywatne dane i stanowi materiał dla przyszłych autorów, a nie gotową instrukcję wykonawczą.

## Optional TODO / Opcjonalne TODO

A community contributor may develop a generic migration planner or GUI wizard in the future: explicit measurement mapping, dependency audit, backup validation, reversible entity handover, post-migration Recorder verification and tested rollback. No automatic discovery-based destructive changes. Test additional source types and database backends before enabling writes.

Opcjonalny kierunek rozwoju: uniwersalny kreator migracji z audytem, świadomym zatwierdzeniem mapowania, kontrolą kopii, odwracalnym przejęciem i walidacją Recorder. Wymaga osobnych testów dla innych źródeł i baz danych. Nie jest warunkiem wydania 1.0.0, nie ma przypisanej wersji ani terminu realizacji. Wkład społeczności jest mile widziany.
