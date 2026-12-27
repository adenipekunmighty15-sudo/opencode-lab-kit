---
name: Download To Windows Explorer
description: Always save every downloaded file into the user's Windows Downloads folder and show it in File Explorer. Apply to every download performed on this Windows machine, including large images such as the Kali Linux VirtualBox VM.
---

# Download To Windows Explorer

Whenever this session downloads anything on this Windows machine, follow these rules automatically:

1. **Destination:** Save every download into `$env:USERPROFILE\Downloads` (i.e. `$env:USERPROFILE\Downloads`), using the official filename from the source. Use `curl.exe -L --fail -o <full path>` so the file lands directly in Downloads — never leave it in a temp directory.
2. **Verify:** Confirm the file exists, is non-zero, and (when a published checksum or signature is available) verify it.
3. **Show in File Explorer:** Open Windows Explorer pointing at the Downloads folder with the file selected, so the user can see it immediately:
   - `Start-Process explorer.exe -ArgumentList '/select,', '<full path>'`
   - For larger downloads or extracted tool folders, also open the folder itself (`Start-Process explorer.exe -ArgumentList <folder>`).
4. **Report:** Tell the user the exact path and size of the downloaded file.
5. **Copies:** When the user has a dedicated tools folder on the Desktop (e.g. `Desktop\Ethical Hacking Tools`), also copy the downloaded file there if appropriate, but **always** keep the original in Downloads and show it in Explorer.
6. **Defender:** If Windows Defender blocks a legitimate security tool from an official source, apply a targeted exclusion to that exact path, re-download cleanly, and verify the file is readable — do not disable Defender globally.

This applies to every download, with no exceptions — including large VM images such as `kali-linux-2026.4-virtualbox-amd64.7z` and any future tools or wordlists.

7. **Always announce what comes next:** After every completed step or finished task (download, verification, extraction, install, edit, or error recovery), tell the user in plain English what just finished, whether it succeeded, and **exactly what OpenCode is going to do next** before doing it. Never leave the user wondering what happens next, and never end with a silent or bare "done".
