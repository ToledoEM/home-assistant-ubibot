# Changelog

All notable changes to this integration are documented here. The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/).

## [0.7.0] - 2026-12-27

### Added

- **Voltage** diagnostic sensor, for devices that report it. It shows the supply voltage, from USB or battery.

### Changed

- Sensors become unavailable while Ubibot reports the device as offline. They used to keep the last reading. Automations that use these sensors will see `unavailable` during that time. **Last sync** stays available, so you can see when the device last sent data.

### Fixed

- The WS1 Pro is shown with its model name instead of "Unknown". Other models show the product ID that Ubibot reports.

## [0.6.0] - 2026-12-27

### Added

- When Ubibot rejects the Account Key, Home Assistant asks for a new one. You no longer have to delete and re-add the integration.
- **Reconfigure** changes the Account Key or the update interval of an existing channel.
- **Last sync** diagnostic sensor: when the device last sent data to the Ubibot cloud. The cloud keeps serving the last readings of a device that is offline.
- Downloadable diagnostics, without the Account Key, channel ID, serial number, network addresses or location.
- Releases include `ubibot.zip`, which HACS now downloads. GitHub counts its downloads.

### Changed

- Home Assistant 2024.11.0 or later is required. Older versions were listed as supported, but anything before 2022.11 could not load the integration.
- Sensors have readable names, such as "External temperature". Entity IDs and history stay the same.
- The external probe sensors are created once the device reports probe data. Without a probe, the two old entities are no longer provided and can be deleted.

### Fixed

- Adding a channel twice says that it is already configured. It used to show "Unexpected error".
- A wrong Channel ID has its own error message.
- Error codes from the Ubibot API are recognised and appear in the log.
- The version in `manifest.json` matches the release tag. Release `v0.5.2` reported itself as 0.5.1.
