# Build and convert

Use the [guided setup](../README.md#start) for the complete prompted workflow. The following commands split the same process into reviewable phases. The CLI runs on macOS/Linux, requires Python 3.11+ with requirements.txt installed, and uses Docker for compilation.

## Identify

Connect to the factory hotspot or a network that reaches the stock plug:

```sh
python wion_flash.py inspect --host 192.168.4.1
```

Confirm the physical RC-031W/SP-048W label and factory 1.6.3. The known factory AP MAC may start `3a:2b:78`, while the station MAC starts `38:2b:78`; the inspector labels the station address as a candidate. Explicitly confirm it against the factory ECO identity. `--stock-mac` is the actually advertised factory interface, `--mac` is the reviewed station identity to preserve. Do not reuse someone else's addresses or sample MACs.

## Prepare a new private kit

Reconnect to internet access if necessary. Replace the uppercase placeholders below:

```sh
python wion_flash.py prepare \
  --directory "$HOME/.local/share/wion2home/new-plug" \
  --model RC-031W \
  --mac VERIFIED_STATION_MAC \
  --stock-mac VERIFIED_FACTORY_MAC \
  --stock-host 192.168.4.1 \
  --target-host pending.invalid \
  --name "Patio Plug"
```

Use `--model SP-048W` for that physical strip. For a plug already on the target network, supply its actual IP for both hosts and its verified station MAC for both MACs. SSID/password are prompted; optional `--ssid` supplies only the network name. No Wi-Fi password command-line argument exists. Destination Wi-Fi must support 2.4 GHz WPA2 with an 8–63 byte password.

The builder first fetches dependencies and compiles both configurations with placeholder credentials. Only then does it write per-kit random API, OTA, loader and recovery credentials and compile the real images with Docker networking disabled. The official image is pinned by digest in prepare.py; builds use a non-root user, read-only container root, no capabilities and resource limits. On Apple Silicon the amd64 container needs Docker emulation. Keep Docker running. Optional `--cache /TRUSTED/ESPHOME-CACHE` reuses public toolchains/dependencies; no permission changes are made to an existing shared cache.

The two bank loaders are separately linked at IROM VMAs `0x40201010` and `0x40281010`. Final `esphome.bin` is the complete eboot/application image derived from ESPHome's `firmware.ota.bin`, **DOUT / 1 MiB**, no larger than `0x7b000` (503,808) bytes. Segment XOR, full-image CRC, bank markers, SDK CRC, lengths and kit hashes are checked. Do not rename a generic ESPHome binary into a kit or edit its hashes to bypass these checks.

```sh
python wion_flash.py check --package "$HOME/.local/share/wion2home/new-plug"
```

Preparation/check do not contact the device. Failed builds leave private logs in the kit; fix the build and prepare a new kit. Do not overwrite a kit that has already attempted a device write.

## Dry run and install the loader

```sh
python wion_flash.py convert \
  --package "$HOME/.local/share/wion2home/new-plug" \
  --backup "$HOME/.local/share/wion2home/recovery/after-loader.bin" \
  --second-backup /ANOTHER/DISK/new-plug/after-loader.bin
```

This dry run sends no device traffic. Backup paths must be new/distinct; a separate disk is preferable. Two files on the same disk do not protect against disk loss. Reconnect to the factory network, leave every outlet empty, then run the same command with **`--write --outlets-empty --loader-only`**.

The converter rechecks the exact live identity/version before sending a factory START and loader payload. Explicit bank rejection permits the other bank; timeouts/ambiguous replies never trigger an automatic upload retry. A kit with any prior START/write/unknown journal event cannot repeat factory installation. Do not create another kit to bypass this gate.

`--loader-only` stops after installation. The loader joins the destination Wi-Fi; backup/staging/boot commit have not happened yet. The factory hotspot may disappear normally. Use your router to find the loader by station MAC, then connect the computer to a network that reaches it.

## Finish

```sh
python wion_flash.py resume \
  --package "$HOME/.local/share/wion2home/new-plug" \
  --target-host VERIFIED_LOADER_IP \
  --backup "$HOME/.local/share/wion2home/recovery/after-loader.bin" \
  --second-backup /ANOTHER/DISK/new-plug/after-loader.bin \
  --write --outlets-empty
```

`resume` authenticates the loader and verifies actual ESP8266EX/1 MiB/MAC/bank layout. It reads the complete flash, checks the device's SHA256, saves/verifies both private copies and confirms the active loader matches the kit. Then it stages/hash-checks ESPHome and commits boot sector0 last. Final verification uses the native encrypted API and independently checks MAC, hostname and pinned ESPHome version; no relay commands are sent.

If factory and target networks are both reachable continuously, omit `--loader-only` from write-enabled `convert` and provide the actual target address when preparing. Otherwise use the split handoff above.

After completion, test the physical button twice and confirm the relay/indicator on both presses. With outlets empty, cold-power the plug and check the outlet stays OFF. HA enrollment is separate; use the private API encryption key. Retain the whole kit and both recovery copies. Consult [recovery](recovery.md) before any retry.
