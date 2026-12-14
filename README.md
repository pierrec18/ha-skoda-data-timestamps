# Škoda Data Timestamps

Read-only Home Assistant companion to the **official Škoda integration**. Exposes the actual `carCapturedTimestamp` for battery/charging, odometer, vehicle status and climate, where supplied by the API.

## Install

1. Configure the official **Škoda** integration first.
2. In Marketplace / HACS, add `pierrec18/ha-skoda-data-timestamps` as a custom **Integration** repository and install it.
3. Restart Home Assistant if requested. Add **Škoda Data Timestamps** under Settings → Devices & services, then select your existing Škoda entry.
4. Add its timestamp entities to your dashboard. Home Assistant shows timestamp sensors in local time and supports relative age.

## What the times mean

These are **vehicle capture times**, not the time Home Assistant last polled the cloud or the last time the battery percentage changed. The official API library does not expose a capture timestamp for parking position, so no position timestamp sensor is created. Each supported resource has an independent timestamp; no combined “everything fresh” timestamp is invented. Missing/malformed/timezone-less timestamps remain unknown; a failed or unloaded source is unavailable. Resources absent at setup are omitted (reload the companion if capabilities change).

## Authentication and lifecycle

No credentials, tokens, VINs or account data are copied into this companion. It subscribes to the existing official coordinator and makes **zero extra network requests**, including on manual entity refresh. Authentication/reauthentication and polling stay entirely with the official integration. Unloading the source marks sensors unavailable; reloading it reconnects the companion to the new coordinator. Uninstalling this companion does not modify the source. One companion entry per official entry; multiple cars are supported.

Requires Home Assistant **2026.12.2+**. This uses the official integration’s internal `runtime_data.coordinator` interface, not a public extension API; future Core changes may require updates. Unofficial project, not affiliated with Škoda Auto.

## Development

```sh
python3.14 -m venv .venv
.venv/bin/pip install -r requirements-ha-test.txt
.venv/bin/python scripts/test_homeassistant.py
.venv/bin/ruff check .
.venv/bin/ruff format --check .
```

Tests run the target Home Assistant Core with sockets disabled. See [VALIDATION.md](VALIDATION.md) for what has actually been checked.

## Removal / rollback

Remove the **Škoda Data Timestamps** entry and its dashboard cards, then uninstall this repository in Marketplace. Leave the official Škoda entry untouched. Release archives contain the integration-directory contents (not `/config`); Marketplace installs into `/config/custom_components/skoda_data_timestamps/`.
