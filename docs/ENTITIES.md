# Entity contract / Kontrakt encji

New installations use `sensor.solplanet_local_` as the initial entity ID prefix. Existing entity registry IDs are retained, including migrated IDs. Unique IDs use inverter serial plus a stable key. Do not change them by editing storage.

| Suffix | Measurement / Pomiar | Unit | State class |
|---|---|---|---|
| falownik | Raw status and attributes / status i atrybuty | – | – |
| falownik_moc | AC power / moc AC | kW | measurement |
| falownik_suma | Lifetime PV energy / energia całkowita | kWh | total_increasing |
| falownik_dzisiaj | Daily PV energy / energia dzienna | kWh | total_increasing |
| falownik_temperatura | Temperature / temperatura | °C | – |
| falownik_acfN_v | AC phase voltage / napięcie fazy | V | – |
| falownik_acfN_a | AC phase current / prąd fazy | A | – |
| falownik_pvN_v | PV string voltage / napięcie PV | V | – |
| falownik_pvN_a | PV string current / prąd PV | A | – |
| falownik_czas_pracy | Runtime / czas pracy | h | – |
| falownik_awaria | Error code / kod błędu | – | – |
| grid_power | Signed grid power / moc sieciowa | W | measurement |
| grid_import_total | Grid import lifetime / import całkowity | kWh | total_increasing |
| grid_export_total | Grid export lifetime / eksport całkowity | kWh | total_increasing |
| grid_import_today | Grid import today / import dzienny | kWh | total_increasing |
| grid_export_today | Grid export today / eksport dzienny | kWh | total_increasing |

Only observed channels are created. PV2+ and daily meter values are disabled by default. Power direction and meter units must be validated on the actual device. The reference profile has 15 enabled inverter sensors plus three enabled grid sensors, if available. No sensor is automatically assigned to the Energy dashboard.
