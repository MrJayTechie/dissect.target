from __future__ import annotations

import plistlib
from datetime import datetime, timezone
from typing import TYPE_CHECKING

from dissect.target.exceptions import UnsupportedPluginError
from dissect.target.helpers.record import TargetRecordDescriptor
from dissect.target.plugin import Plugin, export

if TYPE_CHECKING:
    from collections.abc import Iterator

    from dissect.target.helpers.fsutil import TargetPath
    from dissect.target.target import Target


MacOSVersionRecord = TargetRecordDescriptor(
    "macos/osinfo/version",
    [
        ("string", "product_name"),
        ("string", "product_version"),
        ("string", "build_version"),
        ("path", "source"),
    ],
)

MacOSInstallDateRecord = TargetRecordDescriptor(
    "macos/osinfo/install_date",
    [
        ("datetime", "ts_installed"),
        ("path", "source"),
    ],
)

VERSION_PATH = "/System/Library/CoreServices/SystemVersion.plist"
SETUP_PATH = "/private/var/db/.AppleSetupDone"


class MacOSInfoPlugin(Plugin):
    """macOS OS version and install-date plugin.

    Parses ``SystemVersion.plist`` for the installed macOS product name, version,
    and build number, and exposes the modification time of ``.AppleSetupDone``
    as a proxy for the initial OS install/setup date.
    """

    __namespace__ = "osinfo"

    def __init__(self, target: Target) -> None:
        super().__init__(target)
        self._version_path: TargetPath | None = None
        self._setup_path: TargetPath | None = None

        version_path = self.target.fs.path(VERSION_PATH)
        if version_path.exists():
            self._version_path = version_path

        setup_path = self.target.fs.path(SETUP_PATH)
        if setup_path.exists():
            self._setup_path = setup_path

    def check_compatible(self) -> None:
        """Verify that at least one macOS OS-info source file is present."""
        if self._version_path is None and self._setup_path is None:
            raise UnsupportedPluginError("No macOS OS-info files found on target")

    @export(record=MacOSVersionRecord)
    def version(self) -> Iterator[MacOSVersionRecord]:
        """Yield macOS OS version records parsed from ``SystemVersion.plist``.

        Yields:
            One ``MacOSVersionRecord`` per ``SystemVersion.plist`` found on the target.
        """
        if self._version_path is None:
            return

        try:
            with self._version_path.open("rb") as fh:
                data = plistlib.load(fh)
        except Exception as e:
            self.target.log.warning("Error parsing SystemVersion.plist %s", self._version_path)
            self.target.log.debug("", exc_info=e)
            return

        yield MacOSVersionRecord(
            product_name=data.get("ProductName", ""),
            product_version=data.get("ProductVersion", ""),
            build_version=data.get("ProductBuildVersion", ""),
            source=self._version_path,
            _target=self.target,
        )

    @export(record=MacOSInstallDateRecord)
    def install_date(self) -> Iterator[MacOSInstallDateRecord]:
        """Yield the macOS install/setup date derived from ``.AppleSetupDone`` mtime.

        Yields:
            A single ``MacOSInstallDateRecord`` containing the timezone-aware UTC timestamp.
        """
        if self._setup_path is None:
            return

        try:
            mtime = self._setup_path.stat().st_mtime
        except Exception as e:
            self.target.log.warning("Error reading .AppleSetupDone %s", self._setup_path)
            self.target.log.debug("", exc_info=e)
            return

        yield MacOSInstallDateRecord(
            ts_installed=datetime.fromtimestamp(mtime, tz=timezone.utc),
            source=self._setup_path,
            _target=self.target,
        )
