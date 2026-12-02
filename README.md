# wion2home

Convert supported factory WiOn smart plugs directly to **ESPHome over Wi-Fi**, without opening them. This macOS/Linux command-line tool builds firmware for your Wi-Fi, installs a temporary loader, verifies two recovery copies, then installs and verifies encrypted ESPHome. No Windows app or Tasmota intermediate installation.

## Supported plugs

- **RC-031W** indoor plug and **SP-048W** outdoor strip.
- Reviewed factory **1.6.3**, **ESP8266EX / 1 MiB** only. Model labels alone do not establish chip/layout; the loader checks actual hardware before the final installation.
- GPIO15 outlet, GPIO13 button with 30 ms debounce, **outlet OFF after startup**. The reviewed outdoor strip exposes one shared relay, not individually controlled outlets. Wi-Fi/status LED stays unassigned.

Underlying ESPHome configurations and the factory-to-loader method have prior hardware testing on both models. This repository's new combined CLI is regression/build-tested; a complete live conversion with this exact CLI is still pending. See [verification status](docs/status.md).

## Start

Requires **Python 3.11+**, running **Docker**, and internet access for the initial firmware dependency downloads. Docker uses the pinned official ESPHome 2026.10.2 image; no local compiler installation is needed. Install the Python verification dependency first:

```sh
git clone https://github.com/porcuswine/wion2home.git
cd wion2home
python3 -m venv .venv
. .venv/bin/activate
python -m pip install -r requirements.txt
python wion_flash.py setup
```

The guided command asks for the physical model, factory address, destination Wi-Fi and private recovery locations. Wi-Fi passwords are entered with terminal echo hidden. It walks you through switching computer networks, builds the images, installs the loader and finishes ESPHome. **You switch computer Wi-Fi manually**; Ethernet plus a separate Wi-Fi adapter avoids losing internet during those steps. Keep every outlet empty throughout conversion and the first hardware checks.

The factory setup address is usually `192.168.4.1`. Confirm the exact discovered factory identity and station MAC. The loader joins the target Wi-Fi you supplied; find its address in your router and match that MAC before resuming. The computer must be able to reach it locally; client isolation or VLAN rules may block access. The tool does not change router policies, enroll HA devices or operate outlets for testing.

[Step-by-step build and conversion](docs/conversion.md) · [Recovery](docs/recovery.md) · [Firmware and future OTA](docs/esphome.md)

## Home Assistant and later updates

After conversion, add the plug through HA's ESPHome integration using its verified IP and the API encryption key from your **private** kit. HA is optional; another native ESPHome client can also control it. ESPHome does not provide the WeMo emulation used by `wion2wemo`, so conversion alone does not give an Echo direct control.

Retain the kit's `esphome.yaml`, `wion_mac.h` and `secrets.yaml`: they preserve the station MAC, Wi-Fi, API and OTA credentials for future builds. Later updates use normal **ESPHome native OTA**, never this factory converter. The repo includes [sanitized example configurations](examples/README.md) for both models.

## Recovery and privacy

Backups are full-flash copies taken **after the loader is installed**, not pristine pre-modification factory images. They contain device/Wi-Fi secrets. The boot transition can fail and require opening an **unplugged** device for 3.3 V serial recovery. Do not flash an unknown model/version or substitute an unvalidated binary.

Keep kits, generated images, keys, dumps and logs outside every Git checkout. New kits and backup files are never overwritten. Interrupted uploads/staging/commit are not automatically repeated. After a possible completed commit, use the read-only `verify` command and inspect the journal rather than starting again.

## Development checks

```sh
python -m unittest discover -s . -p 'test_*.py' -v
python tools/check_repo.py
```

These tests never contact or flash a plug. The source provenance and upstream components are described in [NOTICE.md](NOTICE.md).
