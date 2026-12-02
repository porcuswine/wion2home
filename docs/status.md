# Verification status

## Prior hardware evidence

The underlying bank-loader-to-ESPHome conversion, ESP8266EX/1 MiB identity, GPIO15 relay, GPIO13 button, station-MAC preservation, encrypted API and subsequent encrypted native OTA were verified on an RC-031W and SP-048W before this repository was created. Outdoor button debounce was corrected and physically verified. This history supports the configuration/layout; it is not a live test of the new CLI.

## This repository

Offline regression tests cover image corruption/size/CRC, factory identity and correlated START replies, no upload on ambiguous START, backup-before-staging/commit, post-loader hash checks, private stores, no-network dry runs, interrupted-operation journal gates, exclusive per-kit write lock, configuration/build ordering and encrypted API identity verification. The build pipeline is checked with non-deployment fixture identities/network values. No devices, router settings or home configuration are changed by those checks.

On December 1, 2026 (America/New_York), all 38 local regression tests passed. The actual pinned Docker build completed both complete model kits: final ESPHome images are 377,744 bytes each, and both bank-specific loaders also fit the 503,808-byte limit. All image checks passed. The native API client constructor/disconnect was checked against installed aioesphomeapi 46.6.0 without opening a device connection. [Selected build metadata](build-verification.json) records image sizes/hashes and checked build-source hashes; generated credentials and images remain outside Git. Complete physical factory-to-ESPHome conversion using this exact repository, physical button/cold-power behavior of the newly built images and native OTA on that new installation still require a selected empty-outlet device test. Do not treat successful compilation or mocked API verification as physical confirmation.
