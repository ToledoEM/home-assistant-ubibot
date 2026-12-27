# Ubibot Integration for Home Assistant

[![Home Assistant](https://img.shields.io/badge/Home%20Assistant-custom%20integration-41BDF5.svg)](https://www.home-assistant.io/)
[![Version](https://img.shields.io/github/v/release/ToledoEM/home-assistant-ubibot?label=version)](https://github.com/ToledoEM/home-assistant-ubibot/releases/latest)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)
[![CI](https://github.com/ToledoEM/home-assistant-ubibot/actions/workflows/ci.yml/badge.svg)](https://github.com/ToledoEM/home-assistant-ubibot/actions/workflows/ci.yml)
[![Release](https://github.com/ToledoEM/home-assistant-ubibot/actions/workflows/release.yml/badge.svg)](https://github.com/ToledoEM/home-assistant-ubibot/actions/workflows/release.yml)

![ubibot](https://toledoem.github.io/img/logo.png "Ubibot")

A Home Assistant integration for Ubibot IoT environmental sensors, providing real-time monitoring of temperature, humidity, light levels, and more.

## Supported Devices

- Ubibot WS1
- Ubibot WS1 Pro
- External RS485 probe ([Temperature & Humidity Probe](https://store.ubibot.com/collections/external-sensors/products/temperature-and-humidity-probe))

## Available Sensors

Each Ubibot device will create the following sensors in Home Assistant:

| Sensor                 | Description                               | Unit |
| ---------------------- | ----------------------------------------- | ---- |
| Temperature (Internal) | Internal temperature sensor               | °C   |
| Temperature (External) | External probe temperature (if connected) | °C   |
| Humidity (Internal)    | Internal humidity sensor                  | %    |
| Humidity (External)    | External probe humidity (if connected)    | %    |
| Light Level            | Ambient light sensor                      | lux  |
| WiFi Signal            | WiFi signal strength                      | dBm  |
| Voltage                | Supply voltage, from USB or battery       | V    |
| Last Sync              | When the device last sent data to Ubibot  | -    |

The voltage and external probe sensors are created once the device reports those values.

While Ubibot reports the device as offline, its sensors are unavailable. Last Sync stays available and shows when the device last sent data.

## Requirements

Before installing, you'll need:

- Home Assistant 2024.11.0 or later
- A Ubibot account
- Your Ubibot Account Key
- Your device's Channel ID

<!-- ha-marketplace:exclude-start -->
## Installation

### Marketplace (recommended)

[![Open this repository in the Marketplace](https://my.home-assistant.io/badges/marketplace_repository.svg)](https://my.home-assistant.io/redirect/hacs_repository/?owner=ToledoEM&repository=home-assistant-ubibot&category=integration)

1. Use the button, or go to Settings > Marketplace, select "Add from link" and enter `https://github.com/ToledoEM/home-assistant-ubibot`. Home Assistant asks you to connect a GitHub account the first time you add a custom repository
2. Open Ubibot in the Marketplace and select "Install"
3. If Home Assistant asks for a restart, restart it. Updates always need one

The Marketplace is part of Home Assistant 2026.11 and later. On older versions the button opens HACS, if you have it installed.

### Manual Installation

1. Download this repository
2. Copy the `custom_components/ubibot` folder to your Home Assistant's `custom_components` directory
3. Restart Home Assistant

<!-- ha-marketplace:exclude-end -->

## Configuration

[![Add the integration to Home Assistant](https://my.home-assistant.io/badges/config_flow_start.svg)](https://my.home-assistant.io/redirect/config_flow_start/?domain=ubibot)

Once it is installed, use the button or set it up by hand:

1. Go to Settings > Devices & Services
2. Click "+ ADD INTEGRATION"
3. Search for "Ubibot"
4. Enter:
   - Account Key (from your Ubibot account)
   - Channel ID (from your device settings)
   - Update Interval (optional, defaults to 300 seconds)

To find your Account Key and Channel ID:

1. Log in to [Ubibot Cloud](https://console.ubibot.com)
2. Go to "Account Settings" -> "Security Settings" for your Account Key
3. Go to "Console Dashboard" and select your device for the Channel ID

To change the Account Key or the update interval later, open the integration and choose "Reconfigure". If Ubibot rejects the Account Key, Home Assistant asks you for a new one.

## Troubleshooting

Common issues and solutions:

### No Sensors Appear

- Verify your Account Key and Channel ID
- Check if your Ubibot device is online
- Look for errors in Home Assistant logs
- Ensure your device is reporting data to Ubibot Cloud

### Sensor Updates Are Delayed

- Check your network connection
- Verify the Update Interval setting
- Check the Last Sync sensor. The device uploads on its own schedule, which you set in the Ubibot app, so readings can be older than the Update Interval

### Error Messages

- "Invalid Account Key": Check your Account Key
- "Invalid Channel ID": Check your Channel ID
- "Failed to get data from Ubibot": Check your internet connection and try again later
- "Unexpected error": Check Home Assistant logs for detailed error messages

## Contributing

This integration is based on the work of [@ms32035](https://github.com/ms32035/home-assistant-ubibot) and welcomes community contributions.

To contribute:

1. Fork the repository
2. Turn on the git hooks, which check commit messages: `git config core.hooksPath .githooks`
3. Create a branch named `<type>/<short-slug>`, for example `fix/reauth-message`
4. Write commit messages as `type(scope): imperative summary`. The full rules are in [`.githooks/commit-lint.sh`](.githooks/commit-lint.sh)
5. Submit a Pull Request

To run the tests with [uv](https://docs.astral.sh/uv/):

```sh
uv run --no-project --python 3.14 --with-requirements requirements_test.txt pytest
```

## Support

- Report issues on [GitHub](https://github.com/ToledoEM/home-assistant-ubibot/issues)
- Read the [Ubibot API Documentation](https://www.ubibot.io/platform-api/)

## Releases & Versioning

- Integration releases use semantic versioning (for example `0.7.0`)
- Git tags / GitHub releases should use the `vX.Y.Z` format (for example `v0.7.0`)
- Publishing a release attaches `ubibot.zip`, with the `manifest.json` version set from the tag (without the leading `v`)
- Changes are listed in [CHANGELOG.md](CHANGELOG.md)

## License

This project is licensed under the MIT License. See the LICENSE file for details.
