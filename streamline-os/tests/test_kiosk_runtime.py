import importlib.util
from importlib.machinery import SourceFileLoader
import json
import os
import sys
import tempfile
import threading
import unittest
import urllib.error
import urllib.request
from pathlib import Path
from unittest import mock


WORKSPACE_ROOT = Path(__file__).resolve().parents[2]
KIOSK_SCRIPT = WORKSPACE_ROOT / "streamline-os/config/includes.chroot/usr/local/bin/streamline-kiosk"
REMOTE_LIB = WORKSPACE_ROOT / "streamline-os/config/includes.chroot/usr/local/lib/streamline"
MODULE_NAME = "streamline_kiosk_runtime_tests"


class KioskRuntimeTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.home = tempfile.TemporaryDirectory()
        cls.original_home = os.environ.get("HOME")
        os.environ["HOME"] = cls.home.name
        sys.path.insert(0, str(REMOTE_LIB))
        loader = SourceFileLoader(MODULE_NAME, str(KIOSK_SCRIPT))
        spec = importlib.util.spec_from_loader(MODULE_NAME, loader)
        if spec is None or spec.loader is None:
            raise RuntimeError("Could not load the Streamline kiosk helper.")
        cls.kiosk = importlib.util.module_from_spec(spec)
        sys.modules[MODULE_NAME] = cls.kiosk
        spec.loader.exec_module(cls.kiosk)

    @classmethod
    def tearDownClass(cls):
        sys.modules.pop(MODULE_NAME, None)
        sys.path.remove(str(REMOTE_LIB))
        if cls.original_home is None:
            os.environ.pop("HOME", None)
        else:
            os.environ["HOME"] = cls.original_home
        cls.home.cleanup()

    def setUp(self):
        self.kiosk.runtime.exit_requested.clear()
        self.kiosk.runtime.stop.clear()
        self.kiosk.runtime.clear_profile.clear()
        self.kiosk.runtime.power_action = None
        self.kiosk.runtime.shutdown_callback = None

    def test_firefox_profile_enables_drm_and_preserves_other_preferences(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            profile = Path(temp_dir)
            (profile / "user.js").write_text(
                'user_pref("media.eme.enabled", false);\n'
                'user_pref("custom.preference", true);\n',
                encoding="utf-8",
            )

            self.kiosk._configure_firefox_home(profile)

            user_js = (profile / "user.js").read_text(encoding="utf-8")
            self.assertIn('user_pref("media.eme.enabled", true);', user_js)
            self.assertIn('user_pref("custom.preference", true);', user_js)
            self.assertEqual(user_js.count('user_pref("media.eme.enabled",'), 1)

    def test_edge_profile_sets_dashboard_as_home_without_losing_other_preferences(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            profile = Path(temp_dir)
            default_profile = profile / "Default"
            default_profile.mkdir()
            preferences_path = default_profile / "Preferences"
            preferences_path.write_text(json.dumps({"homepage": "https://example.com/", "keep": True}), encoding="utf-8")

            self.kiosk._configure_edge_home(profile)
            preferences = json.loads(preferences_path.read_text(encoding="utf-8"))

            self.assertEqual(preferences["homepage"], "http://127.0.0.1:8765/")
            self.assertFalse(preferences["homepage_is_newtabpage"])
            self.assertTrue(preferences["keep"])

    def test_exit_marker_suppresses_relaunch_until_boot_id_changes(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            marker_directory = root / "run-lock"
            boot_id_path = root / "boot_id"
            boot_id_path.write_text("boot-one\n", encoding="utf-8")

            self.assertFalse(self.kiosk._exit_requested_until_reboot(marker_directory, boot_id_path))
            self.kiosk._mark_exit_until_reboot(marker_directory, boot_id_path)
            self.assertTrue(self.kiosk._exit_requested_until_reboot(marker_directory, boot_id_path))
            self.kiosk._mark_exit_until_reboot(marker_directory, boot_id_path)

            boot_id_path.write_text("boot-two\n", encoding="utf-8")
            self.assertFalse(self.kiosk._exit_requested_until_reboot(marker_directory, boot_id_path))

    @unittest.skipIf(os.name == "nt", "Windows uses a temporary Edge profile.")
    def test_peacock_test_uses_temporary_private_chrome_profile(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            with mock.patch.dict(os.environ, {"XDG_RUNTIME_DIR": temp_dir}):
                process = mock.Mock()
                with mock.patch.object(self.kiosk.shutil, "which", return_value="/usr/bin/google-chrome-stable"):
                    with mock.patch.object(self.kiosk.subprocess, "Popen", return_value=process) as popen:
                        with mock.patch.object(self.kiosk.threading, "Thread") as thread:
                            message = self.kiosk._open_peacock_test()

            command = popen.call_args.args[0]
            profile_argument = next(argument for argument in command if argument.startswith("--user-data-dir="))
            profile_directory = Path(profile_argument.split("=", 1)[1])
            self.assertIn("--incognito", command)
            self.assertIn("--disable-sync", command)
            self.assertEqual(command[-1], "https://www.peacocktv.com/")
            self.assertTrue(profile_directory.is_dir())
            self.assertIn("temporary private Chrome window", message)
            thread.assert_called_once()
            thread.call_args.kwargs["target"](*thread.call_args.kwargs["args"])
            process.wait.assert_called_once_with()
            self.assertFalse(profile_directory.exists())

    @unittest.skipIf(os.name == "nt", "Windows uses Microsoft Edge.")
    def test_peacock_test_reports_when_google_chrome_is_missing(self):
        with mock.patch.object(self.kiosk.shutil, "which", return_value=None):
            with self.assertRaisesRegex(RuntimeError, "Google Chrome is not installed"):
                self.kiosk._open_peacock_test()

    def test_windows_peacock_test_uses_temporary_private_edge_profile(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            process = mock.Mock()
            with mock.patch.object(self.kiosk, "IS_WINDOWS", True):
                with mock.patch.object(self.kiosk, "_find_edge", return_value="msedge.exe"):
                    with mock.patch.object(self.kiosk, "_open_process", return_value=process) as open_process:
                        with mock.patch.object(self.kiosk.threading, "Thread") as thread:
                            message = self.kiosk._open_peacock_test()

            command = open_process.call_args.args[0]
            profile_argument = next(argument for argument in command if argument.startswith("--user-data-dir="))
            profile_directory = Path(profile_argument.split("=", 1)[1])
            self.assertIn("--inprivate", command)
            self.assertEqual(command[-1], "https://www.peacocktv.com/")
            self.assertTrue(profile_directory.is_dir())
            self.assertIn("temporary private Edge window", message)
            thread.assert_called_once()
            thread.call_args.kwargs["target"](*thread.call_args.kwargs["args"])
            process.wait.assert_called_once_with()
            self.assertFalse(profile_directory.exists())

    def test_windows_wifi_and_restart_use_native_windows_actions(self):
        runtime = self.kiosk.KioskRuntime()
        with mock.patch.object(self.kiosk, "IS_WINDOWS", True):
            self.assertEqual(
                self.kiosk._wifi_settings_command(),
                ["explorer.exe", "ms-settings:network-wifi"],
            )
            with mock.patch.object(self.kiosk.subprocess, "run") as run:
                with mock.patch.object(self.kiosk.threading, "Timer") as timer:
                    runtime.execute_power_action("reboot")
        self.assertEqual(run.call_args.args[0], ["shutdown.exe", "/r", "/t", "0"])
        self.assertTrue(run.call_args.kwargs["check"])
        self.assertEqual(
            run.call_args.kwargs["creationflags"],
            getattr(self.kiosk.subprocess, "CREATE_NO_WINDOW", 0x08000000),
        )
        timer.assert_called_once()

    def test_windows_kiosk_launches_edge_with_a_dedicated_persistent_profile(self):
        runtime = self.kiosk.KioskRuntime()
        process = mock.Mock()
        process.poll.return_value = None
        with tempfile.TemporaryDirectory() as temp_dir:
            profile = Path(temp_dir) / "EdgeProfile"
            windows_root = Path(temp_dir) / "Streamline"
            with mock.patch.object(self.kiosk, "IS_WINDOWS", True):
                with mock.patch.object(self.kiosk, "WINDOWS_ROOT", windows_root):
                    with mock.patch.object(self.kiosk, "PROFILE_ROOT", profile):
                        with mock.patch.object(self.kiosk, "_find_edge", return_value="msedge.exe"):
                            with mock.patch.object(self.kiosk, "_open_process", side_effect=lambda command, **_kwargs: (runtime.stop.set(), process)[1]) as open_process:
                                with mock.patch.object(self.kiosk.subprocess, "run"):
                                    runtime.supervise_browser()
            preferences = json.loads((profile / "Default" / "Preferences").read_text(encoding="utf-8"))
            self.assertTrue(profile.is_dir())
        command = open_process.call_args.args[0]
        self.assertIn(f"--user-data-dir={profile}", command)
        self.assertIn(f"--load-extension={windows_root / 'browser-extension'}", command)
        self.assertIn("--app=http://127.0.0.1:8765/", command)
        self.assertIn("--start-fullscreen", command)
        self.assertEqual(preferences["homepage"], "http://127.0.0.1:8765/")

    def test_windows_home_extension_is_complete_and_injects_on_provider_sites(self):
        extension_root = WORKSPACE_ROOT / "streamline-windows" / "browser-extension"
        manifest = json.loads((extension_root / "manifest.json").read_text(encoding="utf-8"))
        content_script = manifest["content_scripts"][0]

        self.assertEqual(manifest["manifest_version"], 3)
        self.assertIn("http://*/*", content_script["matches"])
        self.assertIn("https://*/*", content_script["matches"])
        self.assertIn("http://127.0.0.1:8765/*", content_script["exclude_matches"])
        self.assertTrue((extension_root / "home-control.js").is_file())
        self.assertTrue((extension_root / "home-control.css").is_file())

    def test_windows_edge_close_stops_kiosk_without_opening_another_window(self):
        runtime = self.kiosk.KioskRuntime()
        process = mock.Mock()
        process.poll.return_value = 0
        shutdown_callback = mock.Mock()
        runtime.shutdown_callback = shutdown_callback
        with tempfile.TemporaryDirectory() as temp_dir:
            profile = Path(temp_dir) / "EdgeProfile"
            with mock.patch.object(self.kiosk, "IS_WINDOWS", True):
                with mock.patch.object(self.kiosk, "PROFILE_ROOT", profile):
                    with mock.patch.object(self.kiosk, "_find_edge", return_value="msedge.exe"):
                        with mock.patch.object(self.kiosk, "_open_process", return_value=process) as open_process:
                            runtime.supervise_browser()

        self.assertTrue(runtime.stop.is_set())
        self.assertEqual(open_process.call_count, 1)
        shutdown_callback.assert_called_once_with()

    def test_peacock_test_endpoint_returns_launch_result_or_clear_error(self):
        server = self.kiosk.ThreadingHTTPServer(("127.0.0.1", 0), self.kiosk.DashboardHandler)
        server.daemon_threads = True
        server_thread = threading.Thread(target=server.serve_forever, daemon=True)
        server_thread.start()

        def create_request():
            return urllib.request.Request(
                f"http://127.0.0.1:{server.server_port}/api/open-peacock-test",
                data=json.dumps({}).encode("utf-8"),
                headers={
                    "Host": f"{self.kiosk.HOST}:{self.kiosk.PORT}",
                    "Origin": self.kiosk.ALLOWED_ORIGIN,
                    "Content-Type": "application/json",
                },
                method="POST",
            )

        try:
            with mock.patch.object(
                self.kiosk,
                "_open_peacock_test",
                side_effect=["Temporary Chrome session opened.", RuntimeError("Google Chrome is not installed.")],
            ):
                with urllib.request.urlopen(create_request(), timeout=3) as response:
                    self.assertEqual(response.status, 202)
                    self.assertTrue(json.loads(response.read())["accepted"])
                with self.assertRaises(urllib.error.HTTPError) as error:
                    urllib.request.urlopen(create_request(), timeout=3)
                self.assertEqual(error.exception.code, 503)
                self.assertIn("Google Chrome is not installed", error.exception.read().decode("utf-8"))
        finally:
            server.shutdown()
            server.server_close()
            server_thread.join(timeout=3)

    @unittest.skipIf(os.name == "nt", "Linux exit-marker behavior is tested on Linux runners.")
    def test_linux_exit_request_sets_marker_and_stops_runtime(self):
        server = self.kiosk.ThreadingHTTPServer(("127.0.0.1", 0), self.kiosk.DashboardHandler)
        server.daemon_threads = True
        server_thread = threading.Thread(target=server.serve_forever, daemon=True)
        server_thread.start()
        shutdown_callback = mock.Mock()
        self.kiosk.runtime.shutdown_callback = shutdown_callback
        timer_patcher = mock.patch.object(self.kiosk.threading, "Timer")

        try:
            with mock.patch.object(self.kiosk, "IS_WINDOWS", False):
                with mock.patch.object(self.kiosk, "_mark_exit_until_reboot") as mark_exit:
                    with timer_patcher as timer:
                        request = urllib.request.Request(
                            f"http://127.0.0.1:{server.server_port}/api/exit-application",
                            data=json.dumps({}).encode("utf-8"),
                            headers={
                                "Host": f"{self.kiosk.HOST}:{self.kiosk.PORT}",
                                "Origin": self.kiosk.ALLOWED_ORIGIN,
                                "Content-Type": "application/json",
                            },
                            method="POST",
                        )
                        with urllib.request.urlopen(request, timeout=3) as response:
                            payload = json.loads(response.read())
                            self.assertEqual(response.status, 202)
                        self.assertTrue(payload["accepted"])
                        self.assertTrue(self.kiosk.runtime.exit_requested.is_set())
                        mark_exit.assert_called_once_with()
                        timer.assert_called_once_with(0.75, self.kiosk.runtime.exit_streamline)
                        timer.return_value.start.assert_called_once_with()

            self.kiosk.runtime.exit_streamline()
            self.assertTrue(self.kiosk.runtime.stop.is_set())
            shutdown_callback.assert_called_once_with()
        finally:
            server.shutdown()
            server.server_close()
            server_thread.join(timeout=3)

    def test_windows_exit_request_closes_without_reboot_marker(self):
        server = self.kiosk.ThreadingHTTPServer(("127.0.0.1", 0), self.kiosk.DashboardHandler)
        server.daemon_threads = True
        server_thread = threading.Thread(target=server.serve_forever, daemon=True)
        server_thread.start()
        self.kiosk.runtime.shutdown_callback = mock.Mock()

        try:
            with mock.patch.object(self.kiosk, "IS_WINDOWS", True):
                with mock.patch.object(self.kiosk, "_mark_exit_until_reboot") as mark_exit:
                    with mock.patch.object(self.kiosk.threading, "Timer") as timer:
                        request = urllib.request.Request(
                            f"http://127.0.0.1:{server.server_port}/api/exit-application",
                            data=json.dumps({}).encode("utf-8"),
                            headers={
                                "Host": f"{self.kiosk.HOST}:{self.kiosk.PORT}",
                                "Origin": self.kiosk.ALLOWED_ORIGIN,
                                "Content-Type": "application/json",
                            },
                            method="POST",
                        )
                        with urllib.request.urlopen(request, timeout=3) as response:
                            payload = json.loads(response.read())
                            self.assertEqual(response.status, 202)
                        self.assertTrue(payload["accepted"])
                        self.assertIn("desktop or Start menu shortcut", payload["message"])
                        self.assertTrue(self.kiosk.runtime.exit_requested.is_set())
                        mark_exit.assert_not_called()
                        timer.assert_called_once_with(0.75, self.kiosk.runtime.exit_streamline)
                        timer.return_value.start.assert_called_once_with()
        finally:
            server.shutdown()
            server.server_close()
            server_thread.join(timeout=3)


if __name__ == "__main__":
    unittest.main()
