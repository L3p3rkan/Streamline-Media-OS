# Streamline

Streamline puts major streaming services in one simple dashboard for personal devices. **Windows 11 is the current installation target.**

## Install on Windows 11

After these changes are pushed to GitHub, the **Build Windows installer** workflow saves a test ZIP as the `streamline-windows-setup` artifact. A `v0.2.x` release publishes the ZIP and standalone PowerShell installer. The existing `v0.1.x` releases contain Ubuntu installers only.

1. Open the [latest GitHub release](https://github.com/L3p3rkan/Streamline-Media-OS/releases/latest).
2. Download `Streamline-Windows-Setup-<version>-x64.zip` and extract it.
3. Double-click `install-streamline.cmd` in the extracted folder.
4. Approve the administrator prompt to allow the paired iPhone remote on the local network.

Streamline uses Microsoft Edge with a dedicated profile and starts when your Windows account signs in. Service passwords stay in that browser profile. **Settings → Clear login data** erases the profile. **Settings → Wi-Fi setup** opens Windows network settings. See [the Windows guide](streamline-windows/README.md) for updates, phone pairing, and uninstall steps.

The Windows installer is built by GitHub Actions for the `v0.2.x` releases. The existing `v0.1.x` releases are Ubuntu packages and do not install on Windows.

## Existing Ubuntu releases

The published Ubuntu packages remain available in their original releases. New development is Windows-first unless the project owner requests Ubuntu support again. Older Ubuntu build notes are in [`streamline-os/README.md`](streamline-os/README.md).

## Development

- `artifacts/streamline-dashboard` — React dashboard.
- `streamline-os/config/includes.chroot/usr/local/bin/streamline-kiosk` — local HTTP helper with Windows and Linux branches.
- `streamline-os/config/includes.chroot/usr/local/lib/streamline/streamline_remote.py` — local paired phone control.
- `streamline-windows/build-package.ps1` — creates the Windows setup ZIP.
- `.github/workflows/windows-installer.yml` — builds Windows packages and publishes them for `v0.2.x` tags.
