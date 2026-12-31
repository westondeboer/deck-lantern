# Security and privacy

## Download status

The 0.24 Apple silicon preview has an ad hoc signature. It has not been signed with an Apple Developer ID or notarized. The main executable uses the hardened runtime. The bundled Python helper uses a standard ad hoc signature so that it can load its local extensions. The app runs with the current user's file access and is not sandboxed. No administrator privileges are required to run it.

Download from this repository's Releases page. Check the ZIP from the directory containing both release assets.

```sh
shasum -a 256 -c SHA256SUMS.txt
```

The checksum detects a changed or incomplete download. Anyone who can replace both files could also replace the checksum. It is not an independent signature, malware assessment or security audit. Do not disable Gatekeeper. If macOS blocks the preview, consult [Apple's guidance](https://support.apple.com/en-us/102445) or wait for a notarized release.

## Data boundaries

- The bundled reader uses isolated Python with user site packages and bytecode writes disabled. It reads the local Hearthstone log directory and uses offline cache filenames to identify the player. It does not control the game.
- Match records are stored without a count limit in an unencrypted SQLite database under `~/Library/Application Support/Deck Lantern/`. New archives are written with owner-only permissions. The original matches.json stays on disk and can be reimported at startup. Quit the app before removing this folder to clear history. Remaining Hearthstone logs can repopulate it.
- Optional lobby recognition needs macOS Screen Recording access. That system grant is broad. The app scopes capture to the foreground Hearthstone window during logged hero selection. It uses Vision on the device and does not save or transmit those frames.
- Optional portrait downloads contact `art.hearthstonejson.com` for a fixed catalog, independent of the current match. The host can see the IP address and requested URLs. Files are cached in `~/Library/Caches/local.decklantern.overlay/portraits/`. The app does not send match records, logs or screenshots to the service.
- Building from source can also fetch public catalogs, art and the packaged Python runtime. The distributed application does not download or install executable updates.

## Reporting a problem

Please use GitHub private vulnerability reporting if available. Otherwise open an issue asking for a private contact without posting reproduction details, player identifiers, screenshots of your desktop, or raw logs.
