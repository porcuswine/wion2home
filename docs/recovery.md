# Recovery and interruptions

Keep the exact private kit, every journal and both flash copies. Do not delete history, invent a new kit or restart factory conversion to bypass an uncertain START/upload. No automatic rollback or pristine factory-restoration command is provided.

- **Before any START:** an identity rejection has sent no firmware. Correct the actual address/interface MAC in the private profile with Vim only after re-identifying the same stock plug. Preserve station identity, keys and image hashes. Re-run dry-run/check before a first write.
- **After START/loader upload:** the factory network can disappear because the loader joins the target network. Find its station MAC/IP in the router; repair local reachability. If the loader answers and no staging/commit was recorded, `resume` can authenticate it, verify the active loader and obtain fresh backups. It never calls the stock updater.
- **After a backup failure:** neither staging nor commit should have started. Inspect existing recovery files and their hashes; the tool refuses to overwrite them. Preserve them and choose two new paths when a verified loader can safely resume.
- **After staging or a possible commit:** do not repeat convert/resume. A staged loader intentionally refuses automatic commit/reflash. A completed commit may already be running ESPHome; use read-only verification below. Ambiguous boot/staged states require manual diagnosis and may need wired recovery.

```sh
python wion_flash.py verify \
  --package "$HOME/.local/share/wion2home/new-plug" \
  --target-host VERIFIED_CURRENT_IP
```

This connects only to the native encrypted API and checks exact identity/version. It does not send firmware, operate outlets or replay the factory updater. Missing API replies can mean address, Wi-Fi, client isolation, credentials or a failed boot; timeout alone is not proof the flash is bad. Recovery-AP details and native API/OTA credentials are in the private kit. The fallback AP has no captive portal/web server; it provides local network access to the configured API/OTA services.

The full-flash backups are **post-loader**. One stock bank may remain, but boot parameters/device calibration/layout need separate verification before any restoration. Do not write another unit's dump, a generic full image or an unreviewed stock selector. Serial recovery requires the device unplugged from mains and appropriate 3.3 V hardware; never attach a serial adapter to a mains-powered open plug.
