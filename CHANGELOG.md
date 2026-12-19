# Changelog

All notable changes to this project are documented here. The format follows
Keep a Changelog and the versioning follows Semantic Versioning.

## [0.2.0] - 2026-12-19

### Added

- Image on GitHub Container Registry for amd64 and arm64:
  `ghcr.io/mc303/dsmr-p1-hub`. It is public, so pulling it needs no login. The tag
  `main` follows the branch; each release also gets its version, the major.minor
  (`0.2`) and `latest`.

### Changed

- The compose file pulls that image instead of building from the source. To build
  it yourself, see [Build from the source](docs/how-to/build-from-the-source.md).
- The documentation is a short README and, under `docs/how-to/`, one page per task.

### Fixed

- The five-minute summary counts every TCP connection served since the start.
  Before, it showed the clients connected at that moment, almost always none,
  because DSMR Reader connects anew for every reading.
- The container stops at once on Docker's stop signal and on Ctrl+C, with exit
  code 0 and a last log line `Stopped: ...`. Before, a stop waited for Docker's
  grace period and ended with a kill.
- An unreachable MQTT broker shows in the log, `MQTT broker <host>:<port> not
  reached, trying again`, about once a minute. Before, nothing was logged while
  the container kept trying.

## [0.1.0] - 2026-12-17

### Added

- Reads DSMR 2.2, 4 and 5 telegrams from a USB-serial cable, with CRC check.
- MQTT: one topic per value, one raw telegram topic, and Home Assistant discovery
  (16 entities plus two per M-Bus device).
- TCP socket that streams every raw telegram to any number of clients.
- Replay mode, which reads telegrams from a file instead of the cable.
- Compose file for the service; the stack scripts and environment files live on the host.
