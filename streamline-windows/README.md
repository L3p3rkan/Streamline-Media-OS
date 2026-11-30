# StreamMedia for Windows 11

The Windows package uses Microsoft Edge with a separate browser profile. Service sign-ins and saved passwords stay in that profile on this PC. StreamMedia does not collect provider usernames or passwords. The app runs without a console window; existing installs keep their profile and diagnostic logs under `%LOCALAPPDATA%\Streamline` so saved sign-ins carry over.

## Install

1. Download `StreamMedia-Windows-Setup-<version>-x64.zip` and extract it.
2. Open the extracted folder and double-click `install-streamline.cmd`.
3. Approve the Windows administrator prompt to enable local-network access for the paired iPhone remote.
4. Launch StreamMedia from the new desktop shortcut or the Start menu. It does not start automatically after installation or sign-in.

You can also download the standalone `install-streamline.ps1` beside the ZIP and run it from PowerShell; it finds and installs the matching ZIP automatically:

```powershell
powershell -NoProfile -ExecutionPolicy Bypass -File .\install-streamline.ps1
```

The installer uses the Edge already included with Windows 11. **Settings → Wi-Fi setup** opens Windows' network settings, including enterprise Wi-Fi sign-in. Existing browser profiles and phone pairings are preserved during application updates.

Use **Settings → Clear login data** to erase the kiosk browser profile and saved service sign-ins. Use **Power → Quit StreamMedia** or close the kiosk window to stop the app; launch it again from the desktop or Start menu when you want to use it. This does not remove saved logins. To uninstall, run `uninstall-streamline.ps1` from the existing program folder. It removes the shortcuts and firewall rule, but does not erase saved browser data or the program folder; clear login data first if you want to remove it, then delete the program folder manually.

While a streaming site is open, move the pointer to the top edge to reveal the circular home control, then click it to return to the dashboard. The Dashboard button in StreamMedia Remote returns immediately without showing the circle.

## Phone remote

Pair from **Settings → Pair an iPhone**. The remote sends pointer, click, media, and dashboard controls directly over the local network; the PC stores only a hash of the pairing token. The firewall rule is limited to the local subnet. Some university Wi-Fi networks isolate connected devices, which prevents direct phone-to-PC control even when both devices have Wi-Fi.

## Build

The GitHub Actions workflow builds the dashboard on Linux and packages it on Windows. The Windows runner does not install workspace packages; this project intentionally excludes Windows-only native bundles from the shared lockfile.

For a manual package build, first build the dashboard on Linux:

```bash
PORT=4173 BASE_PATH=/ pnpm --filter @workspace/streamline-dashboard run build
```

Then copy `artifacts/streamline-dashboard/dist/public` into the same workspace on Windows and run:

```powershell
.\streamline-windows\build-package.ps1 -Version 0.2.0
```

The package includes the dashboard, the StreamMedia local helper, a portable Python runtime, and PowerShell setup scripts. It does not install Windows itself or change system Wi-Fi credentials.
