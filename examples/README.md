# ESPHome examples

RC-031W.yaml and SP-048W.yaml are sanitized model configurations. Both use the reviewed shared relay/button mapping, safe OFF startup and encrypted API/normal ESPHome OTA. No personal Wi-Fi, device identity, keys or firmware images are included.

For standalone editing, copy the chosen YAML into a private folder outside Git, copy secrets.example.yaml as secrets.yaml, and copy wion_mac.example.h as wion_mac.h. Replace all placeholder secrets, generate a fresh 32-byte base64 API key (`openssl rand -base64 32`) and edit the six address bytes to the **actual verified station MAC**. Never use the example MAC on hardware. Use Vim for terminal editing.

For initial stock OTA conversion, use `wion_flash.py setup`/`prepare` instead. It generates these inputs correctly, builds both bank loaders and enforces size/integrity/backup/boot gates. A standalone ESPHome binary cannot be uploaded directly using the factory updater.
