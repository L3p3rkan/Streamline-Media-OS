# StreamMedia

An easy-to-use streaming dashboard for personal devices. Windows 11 is the current installation target.

## Branding

- The user-facing product name is StreamMedia.
- Keep existing internal slugs, URL schemes, bundle IDs, pairing identifiers, and `%LOCALAPPDATA%\Streamline` profile paths so updates retain saved sign-ins and paired devices.

## Build

- `artifacts/streamline-dashboard` — full-screen dashboard for official streaming provider sites.
- `streamline-windows/README.md` — StreamMedia Windows setup, use, and support notes.
- `streamline-windows/build-package.ps1` builds the Windows x64 setup archive with the dashboard and portable Python runtime.
- `streamline-os/` contains the existing Ubuntu/Debian implementation and published v0.1.x packages. Keep those releases intact, but do not target new Ubuntu releases unless the user asks.
- Generated Windows and Linux packages are ignored by Git and deployment packaging.

## Product

- Opens the dashboard in a dedicated Microsoft Edge app window only when launched from the desktop or Start menu; it does not auto-start.
- Shows a low-profile top-center home control on provider pages to return to the dashboard.
- Uses a separate Edge profile so saved service logins remain on the user's device; the dashboard never sees credentials.
- The Clear Login control erases the dedicated profile, including saved passwords, cookies, and site data.
- Wi-Fi setup opens Windows network settings, including enterprise Wi-Fi options.
- Paired iPhones control pointer, click, media, volume, and dashboard navigation over the local network.
- The first Windows package targets x64 Windows 11.

## Security and support boundaries

- The dashboard must not collect or store provider credentials; sign-in happens only on official provider sites in the dedicated browser.
- Enterprise Wi-Fi passwords and certificates are configured by the owner; do not commit them to this project.
- The phone remote accepts only paired controls from a private local subnet. The Windows firewall rule must be limited to the local subnet.
- Test provider DRM playback and the Windows install/remote-control flows on the target EliteDesk before distribution.
