# wion2home maintenance

- Use Vim for terminal editing, never Nano.
- Command-line macOS/Linux project; no Windows GUI or bundled user-specific images.
- Preserve firmware integrity checks, exact device identity, backup-before-staging/commit ordering, and no-replay journal gates.
- Do not contact, reset, flash or operate an actual plug just to test code. Hardware tests require a selected device and explicit applicable authorization.
- Keep private kits, credentials, firmware dumps, personalized images, home addresses/MACs and logs outside Git. Examples use synthetic values only.
- Clearly distinguish regression/build verification, historical hardware tests and live testing of this repository.
- Run the offline unittest suite and tools/check_repo.py before committing. Build-check pinned ESPHome images after build/configuration changes when a compiler is available.
