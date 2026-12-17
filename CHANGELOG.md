# Changelog

All notable changes to this project are documented here. The format follows
Keep a Changelog and the versioning follows Semantic Versioning.

## [0.1.0] - 2026-12-17

### Added

- Reads DSMR 2.2, 4 and 5 telegrams from a USB-serial cable, with CRC check.
- MQTT: one topic per value, one raw telegram topic, and Home Assistant discovery
  (16 entities plus two per M-Bus device).
- TCP socket that streams every raw telegram to any number of clients.
- Replay mode, which reads telegrams from a file instead of the cable.
- Compose file for the service; the stack scripts and environment files live on the host.
