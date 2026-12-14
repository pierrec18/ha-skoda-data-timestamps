# Validation

Target: Home Assistant Core 2026.12.2 / Python 3.14, skoda-public-api 1.4.0.

Automated checks: real Home Assistant entry setup, config flow, duplicate handling, parsing, coordinator updates, source failure/recovery, companion unload/reload and source coordinator replacement. Test sockets are disabled. No simulated test calls Škoda.

Live verification and exact sensor values are checked at deployment. Values are not included here to avoid publishing private vehicle activity. Browser rendering is a separate check from saved dashboard configuration.
