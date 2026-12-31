"""
intel_broadwell.py: Intel Broadwell detection
"""

from ..base import BaseHardware, HardwareVariant, HardwareVariantGraphicsSubclass

from ...base import PatchType

from ...shared_patches.monterey_gva    import MontereyGVA
from ...shared_patches.monterey_opencl import MontereyOpenCL

from .....constants  import Constants
from .....detections import device_probe

from .....datasets.os_data import os_data


class IntelBroadwell(BaseHardware):

    def __init__(self, xnu_major, xnu_minor, os_build, global_constants: Constants) -> None:
        super().__init__(xnu_major, xnu_minor, os_build, global_constants)


    def name(self) -> str:
        """
        Display name for end users
        """
        return f"{self.hardware_variant()}: Intel Broadwell"


    def present(self) -> bool:
        """
        Targeting Intel Broadwell GPUs
        """
        return self._is_gpu_architecture_present(
            gpu_architectures=[
                device_probe.Intel.Archs.Broadwell
            ]
        )

    def hardware_variant(self) -> HardwareVariant:
        """
        Type of hardware variant
        """
        return HardwareVariant.GRAPHICS


    def hardware_variant_graphics_subclass(self) -> HardwareVariantGraphicsSubclass:
        """
        Type of hardware variant subclass
        """
        return HardwareVariantGraphicsSubclass.METAL_31001_GRAPHICS


    def native_os(self) -> bool:
        """
        Dropped support with macOS 13, Ventura
        """
        return self._xnu_major < os_data.ventura.value


    def requires_unpatch(self, oclp_plist: dict) -> bool:
        if self._xnu_major < os_data.tahoe or "Tahoe Graphics" not in oclp_plist:
            return False
        old = oclp_plist.get("Intel Broadwell", {}).get(PatchType.OVERWRITE_SYSTEM_VOLUME, {})
        return old.get("/System/Library/Extensions", {}).get("AppleIntelBDWGraphicsMTLDriver.bundle") == "12.5-25"


    def _model_specific_patches(self) -> dict:
        """
        Model specific patches
        """
        if self._xnu_major == os_data.ventura:
            accelerator, framebuffer = "12.7.6-22", "12.7.6"
        elif self._xnu_major == os_data.sonoma and self._xnu_minor < 4:
            accelerator = framebuffer = "12.7.6-23"
        else:
            accelerator = framebuffer = "12.7.6-23.4"

        metal_driver = "12.7.6-31001"
        if self._xnu_major >= os_data.tahoe:
            metal_driver = "12.7.6-31001-25"
        elif self._xnu_major == os_data.sequoia:
            metal_driver = "12.7.6-31001-24"

        return {
            "Intel Broadwell": {
                PatchType.OVERWRITE_SYSTEM_VOLUME: {
                    "/System/Library/Extensions": {
                        "AppleIntelBDWGraphics.kext":            accelerator,
                        "AppleIntelBDWGraphicsFramebuffer.kext": framebuffer,
                        "AppleIntelBDWGraphicsGLDriver.bundle":  "12.7.6",
                        "AppleIntelBDWGraphicsMTLDriver.bundle": metal_driver,
                        "AppleIntelBDWGraphicsVADriver.bundle":  "12.7.6",
                        "AppleIntelBDWGraphicsVAME.bundle":      "12.7.6",
                        "AppleIntelGraphicsShared.bundle":       "12.7.6",
                    },
                    # Chromium 152 and newer turn down Macs from before 2016, this answers their check
                    "/System/Library/Frameworks/ForceFeedback.framework/Versions/A": {"ForceFeedback": "LegacyMetal"},
                },
            },
        }


    def patches(self) -> dict:
        """
        Patches for Intel Broadwell iGPUs
        """
        if self.native_os() is True:
            return {}

        return {
            **MontereyGVA(self._xnu_major, self._xnu_minor, self._constants.detected_os_version).patches(),
            **MontereyOpenCL(self._xnu_major, self._xnu_minor, self._constants.detected_os_version).patches(),
            **self._model_specific_patches(),
        }
