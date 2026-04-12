from __future__ import annotations

from datetime import datetime, timezone
from typing import TYPE_CHECKING

from dissect.target.plugins.os.unix.bsd.darwin.macos.osinfo import MacOSInfoPlugin
from tests._utils import absolute_path

if TYPE_CHECKING:
    from dissect.target.filesystem import VirtualFilesystem
    from dissect.target.target import Target


def test_macos_osinfo_version(target_macos: Target, fs_macos: VirtualFilesystem) -> None:
    """Test parsing of macOS ``SystemVersion.plist``."""
    system_version = absolute_path("_data/plugins/os/unix/bsd/darwin/macos/osinfo/SystemVersion.plist")
    fs_macos.map_file("/System/Library/CoreServices/SystemVersion.plist", system_version)

    target_macos.add_plugin(MacOSInfoPlugin)

    results = list(target_macos.osinfo.version())

    assert len(results) == 1
    record = results[0]
    assert record.product_name == "macOS"
    assert record.product_version == "15.0"
    assert record.build_version == "24A335"
    assert str(record.source) == "/System/Library/CoreServices/SystemVersion.plist"


def test_macos_osinfo_install_date(target_macos: Target, fs_macos: VirtualFilesystem) -> None:
    """Test that ``.AppleSetupDone`` mtime is exposed as the install date."""
    setup_done = absolute_path("_data/plugins/os/unix/bsd/darwin/macos/osinfo/AppleSetupDone")
    fs_macos.map_file("/private/var/db/.AppleSetupDone", setup_done)

    target_macos.add_plugin(MacOSInfoPlugin)

    results = list(target_macos.osinfo.install_date())

    assert len(results) == 1
    record = results[0]
    assert isinstance(record.ts_installed, datetime)
    assert record.ts_installed.tzinfo == timezone.utc
    assert str(record.source) == "/private/var/db/.AppleSetupDone"
