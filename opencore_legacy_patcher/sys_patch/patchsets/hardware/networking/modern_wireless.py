"""
modern_wireless.py: Modern Wireless detection
"""

from ..base import BaseHardware, HardwareVariant

from ...base import PatchType

from .....constants  import Constants
from .....detections import device_probe

from .....datasets.os_data import os_data


class ModernWireless(BaseHardware):

    def __init__(self, xnu_major, xnu_minor, os_build, global_constants: Constants) -> None:
        super().__init__(xnu_major, xnu_minor, os_build, global_constants)


    def name(self) -> str:
        """
        Display name for end users
        """
        return f"{self.hardware_variant()}: Modern Wireless Coexistence"


    def present(self) -> bool:
        """
        Targeting Modern Wireless
        """
        return isinstance(self._computer.wifi, device_probe.Broadcom) and (
            self._computer.wifi.chipset in [
                device_probe.Broadcom.Chipsets.AirPortBrcm4360,
                device_probe.Broadcom.Chipsets.AirportBrcmNIC,
                # they don't have coexistence
                #device_probe.Broadcom.Chipsets.AirPortBrcmNICThirdParty,
            ]
        )


    def native_os(self) -> bool:
        """
        Dropped support with macOS 14, Sonoma
        """
        return self._xnu_major < os_data.sonoma.value


    def hardware_variant(self) -> HardwareVariant:
        """
        Type of hardware variant
        """
        return HardwareVariant.NETWORKING


    def requires_unpatch(self, oclp_plist: dict) -> bool:
        return any(patch in oclp_plist for patch in (
            "Modern Wireless",
            "Modern Wireless Common",
            "Modern Wireless Extended",
            "Legacy Wireless",
            "Legacy Wireless Extended",
        ))


    def patches(self) -> dict:
        """
        Extended modern wireless patches
        """
        if self._xnu_major < os_data.sequoia:
            return {}

        return {
            "Modern Wireless Coexistence": {
                PatchType.OVERWRITE_DATA_VOLUME: {
                    "/Library/PrivilegedHelperTools": {
                        "legacycoexd": "LegacyWiFi",
                    },
                    "/Library/LaunchDaemons": {
                        "org.oclp.legacycoexd.plist": "LegacyWiFi",
                    },
                },
            },
        }
