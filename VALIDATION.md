# Validation

Target: Home Assistant Core 2026.12.2 / Python 3.14, skoda-public-api 1.4.0.

Automated checks: real Home Assistant entry setup, config flow, duplicate handling, parsing, coordinator updates, source failure/recovery, companion unload/reload and source coordinator replacement. Test sockets are disabled. No simulated test calls Škoda.

Live verification and exact sensor values are checked at deployment. Values are not included here to avoid publishing private vehicle activity. Browser rendering is a separate check from saved dashboard configuration.

## Authenticated deployment verification

- Version **1.1.0** installed through Home Assistant Marketplace as a custom integration repository.
- Linked to an existing official Škoda entry without entering or copying credentials; companion entry state `loaded`.
- Exactly **one timestamp sensor** exists for the linked vehicle.
- Its value matches the latest raw `car_captured_timestamp` in the official coordinator diagnostics, allowing the timestamp entity's sub-second serialization truncation.
- Companion unload/re-enable completed successfully without restarting Core; the same unique sensor returned with a valid value. Official source remained loaded.
- A single-line native Markdown card was saved under the Elroq card in the existing Garage view. Readback confirmed the new card and preserved vehicle controls; template evaluation returned the expected local time.
- Dashboard screenshot capability is disabled on this installation, so visual rendering has **not** been verified. This does not claim a browser or mobile rendering test.
- No live source reauthentication or forced source outage was attempted; those lifecycle transitions are covered by isolated automated tests.
