# Virtual Drive Sync

Prototype: Android file sharing / picker -> HTTPS relay -> Windows folder. One-way transfer. Files are removed from the relay after the Windows receiver saves them. Deleting a phone file does not delete the Windows copy.

## Android APK
Open Actions > Build Android APK > latest successful run > Artifacts > virtual-drive-debug. Extract the ZIP and install the APK. This is a debug build, not a Play Store release.

## Relay
Host relay/server.py on a trusted internet-accessible server with Python 3.11+ and persistent disk. Alternatively build relay/Dockerfile with relay as the build context. Set DRIVE_TOKEN to a unique random secret of at least 32 characters and DRIVE_STORAGE to a persistent writable directory. Set HOST=0.0.0.0 and PORT as required by the host. Put it behind a trusted HTTPS reverse proxy; do not expose the HTTP listener directly to the internet. Configure proxy upload limits and timeouts for your files. Default per-file limit is 1 GiB (DRIVE_MAX_BYTES). The relay stores files unencrypted at rest; use a trusted host and encrypted storage. Never commit your token to GitHub. This is a single-user prototype; use only with trusted devices and do not expose it without HTTPS and appropriate host protections.

## Windows
Install Python 3.11 or later. Download windows/receiver.py. In PowerShell, set the following values for the current session, then run:
```powershell
$env:DRIVE_URL = "https://YOUR-RELAY"
$env:DRIVE_TOKEN = "YOUR-SECRET"
$env:DRIVE_FOLDER = "C:\\VirtualDrive"
py .\\receiver.py
```
Keep the receiver running and the PC online. It checks every 10 seconds. Choose a folder you can write to. The .received-ids.json file tracks completed transfers; do not delete it while transfers are pending. Name collisions are handled by adding an ID prefix.

## Android
Enter the same HTTPS relay URL and token, then save settings. Choose files to send, or use Android Share > Virtual Drive. Keep the app open during upload. The app copies each file to temporary cache first. Failed uploads must be selected again. Android may require permission to install an APK.

## Current limitations
This first version is not a mounted Android storage provider: it does not yet appear as a writable drive in the Android Files app, nor does it automatically watch a folder or retry uploads in the background. Windows receiver is a Python script, not yet a standalone installer. No relay hosting is provisioned by this repository. Do not rely on this prototype as your only backup. APK build status is available in Actions.
