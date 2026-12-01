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
