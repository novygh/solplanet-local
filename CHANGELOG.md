# Changelog

## 1.0.0

- Initial public release candidate, based on the verified 0.9.4 implementation.
- Local inverter/meter polling, persistent counter protection, bounded retry, adaptive intervals, PL/EN UI and documentation.
- Holds one-tick PV total and daily corrections without cumulative ratcheting. Isolates larger counter anomalies.
- Stable entity identifiers and read-only migration assessment. Reference-profile production handover verified; no universal automatic migration.
- Marketplace metadata, manufacturer identification artwork from Home Assistant Brands, license and public synthetic regression tests.
