# Changelog

All notable changes to this project are documented here. The format follows
Keep a Changelog and the versioning follows Semantic Versioning.

## [Unreleased]

### Added

- Reads DSMR 2.2, 4 and 5 telegrams from a USB-serial cable, with CRC check.
- MQTT: one topic per value, one raw telegram topic, and Home Assistant discovery.
- TCP socket that streams every raw telegram to any number of clients.
- Replay mode, which reads telegrams from a file instead of the cable.
