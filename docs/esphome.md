# ESPHome configuration and normal OTA

Both reviewed models use `esp01_1m`, DOUT, GPIO15 active-high outlet, GPIO13 active-low pull-up button and 30 ms delayed-on/off debounce. The SP-048W outlets share one relay. Outlet restore mode is ALWAYS_OFF, early pin initialization is disabled, UART logging is disabled and no status LED mapping is assumed. These mappings come from prior verified WiOn conversions; other revisions/chips are not covered.

The generated private `esphome.yaml` includes the station-MAC preservation helper, WPA2 credentials/recovery AP, encrypted native API, password-protected ESPHome OTA, outlet/button and uptime. Each kit gets fresh API/OTA/loader/recovery secrets. There is no web server, MQTT, cloud service or WeMo emulation in the final firmware.

## Home Assistant

Add the device through Settings → Devices & services → ESPHome using its verified address. Supply the kit's `api_encryption_key` from `secrets.yaml` when asked. Discovery can depend on mDNS routing; manual IP entry avoids relying on cross-VLAN broadcasts. Router internet blocks are compatible with local control if the HA-to-device API path is allowed, but this converter does not add those blocks or change isolation.

HA is not required for ESPHome operation, but direct Echo/WeMo control is not included. An Alexa/HA integration or another supported bridge is a separate setup.

## Keep the private source

Retain **esphome.yaml**, **wion_mac.h** and **secrets.yaml** together outside Git. Changing or omitting the MAC helper can change the station address and break DHCP reservations/firewall rules. Do not reuse API/OTA secrets across devices or expose the recovery kit. Copying the config into ESPHome Device Builder requires bringing its include/secret files too; do not paste secrets into a repository.

For later firmware updates, use normal ESPHome Device Builder or the ESPHome CLI's `run`/`upload` flow with the retained configuration and its existing OTA credentials. For example, in an environment with the compatible ESPHome CLI installed:

```sh
esphome run /PRIVATE/KIT/esphome.yaml --device CURRENT_DEVICE_IP
```

That is **native OTA after the initial conversion**, not a wion2home command. Use a matching ESPHome toolchain and review image size before adding features: a 1 MiB device has limited flash and native OTA also needs staging space. Keep recovery copies and verify ordinary native OTA on the exact new installation before depending on it remotely. Upgrading to another ESPHome release requires its own validation; the converter's initial verify expects the pinned kit version.

## Sanitized examples

[examples/](../examples/README.md) shows both model configurations and a placeholder secrets file. The builder generates the actual station-MAC include and random credentials; example values cannot identify your device. Configure/build a fresh kit using the tool for factory conversion rather than substituting a standalone example binary.
