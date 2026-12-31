"""
amd_legacy_gcn.py: AMD Legacy GCN detection
"""

from ..base import BaseHardware, HardwareVariant, HardwareVariantGraphicsSubclass

from ...base import PatchType

from ...shared_patches.amd_opencl import AMDOpenCL
from ...shared_patches.monterey_gva import MontereyGVA
from .....detections import device_probe

from .....datasets.os_data import os_data


class AMDLegacyGCN(BaseHardware):


    @property
    def _extended(self) -> bool:
        # in Ventura and newer, user space bundles are compiled for x86_64h, which is unusable on non-AVX2
        return "AVX2" not in self._computer.cpu.leafs

    def name(self) -> str:
        """
        Display name for end users
        """
        return f"{self.hardware_variant()}: AMD Legacy GCN"


    def present(self) -> bool:
        """
        Targeting AMD Legacy GCN GPUs
        """
        return self._is_gpu_architecture_present(
            gpu_architectures=[
                device_probe.AMD.Archs.Legacy_GCN_7000,
                device_probe.AMD.Archs.Legacy_GCN_8000,
                device_probe.AMD.Archs.Legacy_GCN_9000
            ]
        ) and self._computer.rosetta_active is False # Rosetta 2 mimics an AMD R9 270X


    def native_os(self) -> bool:
        """
        Dropped support with macOS 13, Ventura
        """
        return self._xnu_major < os_data.ventura.value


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


    def requires_kernel_debug_kit(self) -> bool:
        return not self.native_os()


    def requires_unpatch(self, oclp_plist: dict) -> bool:
        # new slim architecture needs userspace to be preserved
        if self._extended:
            return False
        old = oclp_plist.get("AMD Legacy GCN", {}).get(PatchType.OVERWRITE_SYSTEM_VOLUME, {})
        return "AMD Legacy GCN Extended" in oclp_plist or "AMDMTLBronzeDriver.bundle" in old.get("/System/Library/Extensions", {})

    def _x4000_abi(self) -> str:
        if self._xnu_major == os_data.ventura:
            return "22"
        if self._xnu_major == os_data.sonoma and self._xnu_minor < 4:
            return "23"
        return "23.4"

    def _model_specific_patches(self) -> dict:
        """
        Model specific patches
        """
        # AMD never actually removed GCN 1-3 support from Bronze and OpenGL, so keep them stock
        extensions = {
            "AMD7000Controller.kext":        "12.7.6",
            "AMD8000Controller.kext":        "12.7.6",
            "AMD9000Controller.kext":        "12.7.6",
            "AMD9500Controller.kext":        "12.7.6",
            "AMD10000Controller.kext":       "12.7.6",
            "AMDRadeonX4000HWServices.kext": "12.7.6",
            "AMDFramebuffer.kext":           "12.7.6" if self._xnu_float < self.macOS_13_3 else "12.7.6-GCN",
            "AMDSupport.kext":               "12.7.6",

            "AMDRadeonVADriver.bundle":      "12.7.6" if self._extended else "12.7.6-GCN",
            "AMDRadeonVADriver2.bundle":     "12.7.6" if self._extended else "12.7.6-GCN",
        }
        overwrite = {
            "/System/Library/Extensions": extensions,
            # Chromium 152 and newer turn down Macs from before 2016, this answers their check
            "/System/Library/Frameworks/ForceFeedback.framework/Versions/A": {"ForceFeedback": "LegacyMetal"},
        }
        if self._xnu_major >= os_data.tahoe:
            # AMDShared crashes in glass shader?
            overwrite["/System/Library/PrivateFrameworks/RenderBox.framework/Versions/A/Resources"] = {
                "default.metallib": "26.7.4-GCN",
            }

        patches = {"AMD Legacy GCN": {PatchType.OVERWRITE_SYSTEM_VOLUME: overwrite}}
        if not self._extended:
            extensions["AMDRadeonX4000.kext"] = f"12.7.6-{self._x4000_abi()}"
            return patches

        patches["AMD Legacy GCN Extended"] = {
            PatchType.OVERWRITE_SYSTEM_VOLUME: {
                "/System/Library/Extensions": {
                    "AMDRadeonX4000.kext":           f"12.7.6-GCN-Extended-{self._x4000_abi()}",
                    "AMDMTLBronzeDriver.bundle":     f"12.7.6-GCN-Extended-{self._xnu_major}",
                    "AMDShared.bundle":              f"12.7.6-GCN-Extended-{22 if self._xnu_major == os_data.ventura else 23}",
                    "AMDRadeonX4000GLDriver.bundle": "12.7.6",
                },
            },
        }
        return patches


    def patches(self) -> dict:
        if self.native_os():
            return {}

        patches = MontereyGVA(self._xnu_major, self._xnu_minor, self._constants.detected_os_version).revert_patches()
        if self._extended:
            patches.update(AMDOpenCL(self._xnu_major, self._xnu_minor, self._constants.detected_os_version).patches())
        patches.update(self._model_specific_patches())
        return patches
