# Internal Linux 6.12 coverage configurations

For periodic CI across mainline, Android and supported core/SPI SDK modes,
use the validated defconfig catalog in [CI_PROFILES.md](CI_PROFILES.md) and
`ci-profiles.json`. It records the kernel, toolchain and configuration
provenance for each job, with single-command capture examples. The generator
below remains the regeneration workflow for the four broad mainline profiles.

Generate broad compile-only ARM64 configurations for Dolphin, Platypus,
SL261x, and Myna2 outside the kernel repository. These tools do not change
kernel defconfigs, SDK product selection, or the Klocwork server.
Do not deploy these kernels. Keeping tools here does not itself exclude them
from customer SDK packaging; delivery filtering must be handled separately.

## Single-command CI build

The exported configurations in `defconfigs/mainline/` can be loaded by the
normal kernel `defconfig` target. From `sdk/linux_6_12/main`, pass this build command
to kwinject:

```sh
make O="$PWD/.kw-build" KBUILD_ABS_SRCTREE=1 ARCH=arm64 DEBUG= \
    CROSS_COMPILE="$PWD/../../toolchain/aarch64/gcc-arm-aarch64-linux-gnu-15.2.1/bin/aarch64-none-linux-gnu-" \
    KBUILD_DEFCONFIG="../../../../../build/tools/klocwork/defconfigs/mainline/myna2_klocwork_defconfig" \
    defconfig Image modules -j8
```

Use the corresponding Dolphin, Platypus or SL261x file for other profiles.
`KBUILD_DEFCONFIG` is relative to `arch/arm64/configs`, rather than the shell
working directory. This kernel's defconfig rule prepends that directory;
do not pass an absolute filename. Keep the target `defconfig` rather than
`myna2_defconfig`, which would reload the product configuration.

Use a fresh build directory for each compiler capture. `DEBUG=` selects the
vendor release build explicitly: an inherited nonempty `DEBUG` variable can
otherwise select GPU debug objects incompatible with the release headers.
Successful configuration loading does not establish a successful full build;
validate both `Image` and `modules` after changing scan inputs.
All four exported profiles completed this native build on 2026-10-15 using
GCC 15.2.1, kernel `1dc39a7af41b` and Synaptics drivers `dab749ceba9b`.
This verifies compilation and linking; Klocwork coverage must be recaptured
for these configurations.
CI does not need to run the Python generator. Regenerate the snapshots
offline when kernel Kconfig, platform defaults, fragments or toolchain change:

```sh
# From the SDK root; --out must be fresh.
python3 build/tools/klocwork/configure.py \
    --out "$PWD/out/klocwork-regenerate" \
    --cross-compile "$PWD/toolchain/aarch64/gcc-arm-aarch64-linux-gnu-15.2.1/bin/aarch64-none-linux-gnu-" \
    --export-defconfigs build/tools/klocwork/defconfigs/mainline
```

Exports use the kernel's `savedefconfig` target, so they contain the settings
needed to reconstruct the resolved configuration rather than generated host
capability symbols. Regeneration intentionally replaces the exported files;
review their diffs before committing. Kernel sources and kernel defconfigs
are not changed.

## Configure

From the SDK root, using a fresh absolute output directory:

```sh
python3 build/tools/klocwork/configure.py \
    --kernel "$PWD/linux_6_12/main" \
    --out "$PWD/out/klocwork-coverage" \
    --cross-compile aarch64-linux-gnu-
```

Pass `--profile dolphin` (or another platform) to generate only one profile.
Configuration uses the kernel's own Kconfig solver: resolve the product
defconfig and preserve its settings, including disabled unrelated drivers.
Request non-choice bool/tristate symbols declared under `drivers/synaptics`, add the
framework prerequisites in `configs/dependencies.config`, freeze platform
and wireless selections, and resolve the common/profile/variant overrides
with seeded `allnoconfig`. This leaves newly visible upstream options off
unless the seed or native Kconfig selections require them. Existing enabled
product settings take precedence over generic driver requests. GPU IP/features,
SoC clocks and Wi-Fi chip/transport features retain the product settings;
enabling every hardware mode simultaneously is invalid. No whole-kernel
`allmodconfig` is used.

The product's upstream drivers, kernel core and Synaptics dependencies still
compile with `Image modules`. The manifest's `external_additions` lists every
newly enabled bool/tristate outside the Synaptics inventory, including native
Kconfig selections/defaults, for review. Keep explicit prerequisites limited
to required frameworks; do not add unrelated leaf drivers to obtain a broad
build. Some Synaptics requests may remain disabled when dependencies or
platform choices are incompatible; these remain coverage gaps to investigate.

Known source/API incompatibilities and platform-specific build limitations
are listed in `configs/build-exclusions.json`, with reasons and evidence.
The generator disables those options only for the applicable profiles and
records them in each manifest's `build_exclusions`. Drivers excluded for
source/API limitations remain coverage gaps until fixed or captured through
a verified external build. Hardware scope exclusions, such as SATA below,
are outside the current-chip coverage denominator.

SATA is unsupported on current chips and excluded from the testing plan.
Keep `CONFIG_PHY_BERLIN_SATA` disabled; this suppresses both the upstream and
Synaptics Berlin SATA PHY copies. The shared Berlin USB PHY symbol selects
both copies, so the scan configs build it in to avoid duplicate `.ko` names.
These are analysis-only kernels and must not be deployed. The MDIO demux is
built in because this tree's mux consumer header
does not support the modular core correctly. TrustZone is built in because
it uses `__pte_offset_map_lock`, which is not exported to modules. CAN netlink
support supplies the registration and state helpers required by Arasan CAN;
Arasan and the CAN device core are built in for the unexported echo flush
helper. Primary audio and its framework are built in for the generic
interleaving helper. Other audio interfaces whose helpers are absent for a
platform remain explicit exclusions.

The common fragment disables debug information, signing, and warnings as
errors for capture portability. WFB is disabled by default so the normal
wireless module object lists are built. Platypus enables WFB to cover
BCMDHD361's PCIe implementation; Dolphin retains normal PCIe mode, and
Myna2/SL261x retain SDIO. This allocates the wireless modes across the four
existing CI profiles. Platform fragments remain reviewable here.
To explore an alternate variant, change/copy these internal inputs and use a
fresh output directory; do not overwrite a completed profile's generated
headers while analyzing its capture.

Each profile contains `baseline.config`, `seed.config`, `build/.config`,
`configure.log`, `symbols.csv`, and `manifest.json`. Mismatches in the explicit
coverage constraints fail the command. Changes to other positive product
requests (including built-in drivers becoming modules) are recorded for
review in `seed_mismatches`. `disabled-in-all.txt` inventories bool/tristate declarations not
enabled in any requested profile, including unavailable and mutually
exclusive options. This declaration inventory is not Kconfig dependency
analysis and does not prove file or branch coverage.

## Capture locally

```sh
KWINJECT=/path/to/kwinject JOBS=8 \
    sh build/tools/klocwork/capture.sh "$PWD/out/klocwork-coverage/dolphin"
```

Repeat for the other platforms. The default targets are `Image modules`.
For an exploratory Synaptics-only build, supply `drivers/synaptics/` as the
second argument. Such a capture is partial and may need kernel preparation
or a full build. The helper rejects existing capture logs/specifications and
target object files (configuration host tools are allowed) so an incremental
build cannot silently masquerade as a fresh capture. It checks the generated
configuration hash and records targets, compiler, and status in `capture.json`.
It preserves the build exit status in `build.exit` and emits capture
inventory even when compilation fails. Investigate every failure in
`build.log`; compiler invocation does not prove successful compilation.

## Audit the combined capture

```sh
python3 build/tools/klocwork/coverage.py \
    --kernel "$PWD/linux_6_12/main" \
    --spec "$PWD/out/klocwork-coverage/dolphin/kwinject.out" \
    --spec "$PWD/out/klocwork-coverage/platypus/kwinject.out" \
    --spec "$PWD/out/klocwork-coverage/sl261x/kwinject.out" \
    --spec "$PWD/out/klocwork-coverage/myna2/kwinject.out" \
    --out "$PWD/out/klocwork-coverage/combined"
```

Review `sources.csv` and `not-captured.txt`. This is an inventory of C/C++
translation-unit candidates; headers and assembly are not counted. Included
C files, firmware, tests, and obsolete sources need explicit review before
exclusion. External module recipes require their own captured build.
`native_object_present` counts captured sources whose recorded output file
exists. It provides evidence of compilation when the output directory was
fresh; it does not prove analyzer success. Run this audit before cleaning or
moving the output directories.

Four profiles cannot cover all mutually exclusive AVIO/ISP/GPU choices,
wireless implementations/transports, or conditional branches. Add internal
variants only for demonstrated gaps. Preserve source revisions, config
hashes, generated headers, toolchain, build status, and specification with
each local analysis; separately check analyzer failures/exclusions before
claiming analyzed coverage. These scripts neither run analysis nor upload
results. Keep server operations in the approved Klocwork workflow.

Do not silently disable a driver to obtain a green build. Keep the broad
profile as a discovery input and record failures with the owning source and
configuration. A production scan subset must list exclusions and reasons;
excluded code is still a coverage gap. Kconfig dependency warnings also need
review: a `select` can force an option with unmet direct dependencies.

References: [Linux Kconfig](https://docs.kernel.org/6.12/kbuild/kconfig.html),
[Klocwork build specification](https://help.klocwork.com/current/en-us/concepts/formatofthebuildspecificationfileforccprojects.htm).

## Expand internal variants

`--fragment PATH` applies an internal override after the platform constraints
(repeat the option for multiple fragments). Each variant requires a fresh
output root. The manifest records the override paths and hashes. For example:

```sh
python3 build/tools/klocwork/configure.py --profile dolphin \
    --out "$PWD/out/klocwork-sdio" \
    --fragment build/tools/klocwork/configs/variants/wireless-sdio.config
```

`wireless-usb.config` is a discovery input for the USB transport.
Both transport fragments clear PCIe-only runtime-PM and packet-ID settings
so the explicit constraints survive Kconfig resolution. The USB fragment
retains only BCMDHD591 among the numbered implementations: BCMDHD103 lists
USB objects whose sources are absent, and BCMDHD361 has no USB object list.
BCMDHD591 USB is still a discovery input with Linux 6.12 build blockers:
`dbus_usb_linux.c` includes removed `asm/unaligned.h`, and `dhd_common.c`
uses chip-ID helpers not declared for USB. A resolved configuration does not
establish USB coverage; source fixes are required before claiming a complete
USB module build.
Both wireless variants disable WFB because that mode suppresses the normal
module object list in several implementations. Keep the primary profile's
WFB configuration as a separate input rather than assuming both modes build
the same sources.
These are discovery inputs, not verified product
configurations. Inspect dependency warnings, build failures, and capture
results for each variant.

Verify parent Kbuild reachability before relying on a direct directory
target. A directory target missing from its parent's object list can report
"Nothing to be done" without compiling any sources. In the inspected tree,
legacy Mali and Vivante are not traversed by the parent. Trace their existing
external-module/SDK build routes and capture those builds separately; do not
change kernel sources or add parent object entries just for scan coverage.
The Synaptics GPU trace source is identical to
the upstream `drivers/gpu/trace/trace_gpu_mem.c`; adding both to a kernel
would duplicate the tracepoint definition. DSI also needs review of Kconfig
reachability. Combine extra specifications with the four primary profiles
when auditing coverage.

The wireless Kbuild files can default an unset PCIe variable back to `y` and
derive the bus independently of `.config`. When testing SDIO, also pass
`CONFIG_BCMDHD_BUS=sdio CONFIG_BCMDHD_PCIE= CONFIG_BCMDHD_SDIO=y
CONFIG_BCMDHD_USB=` to the capture helper's make arguments. For USB, use
`CONFIG_BCMDHD= DRIVER_TYPE=m CONFIG_BCMDHD_BUS=usb
CONFIG_BCMDHD_PCIE= CONFIG_BCMDHD_SDIO=
CONFIG_BCMDHD_USB=y`. Record these arguments with the capture and verify
that the resulting compiler options and sources match the transport.
The empty `CONFIG_BCMDHD=` make override skips the unnumbered module, which
has no USB objects, while retaining its shared Kconfig feature definitions
in the generated configuration. Keep failed USB discovery captures separate
from the successful primary-profile coverage totals.
`DRIVER_TYPE=m` keeps BCMDHD591's module enabled when the shared
`CONFIG_BCMDHD` make variable is cleared.

`wireless-pcie-wfb.config` isolates BCMDHD361's PCIe/WFB mode. Its Kbuild
deliberately skips PCIe without WFB, whereas BCMDHD103 suppresses its module
in SDIO mode with WFB and BCMDHD591 suppresses its module with WFB.
Keep those modes in separate captures. Pass
`CONFIG_BCMDHD_BUS=pcie CONFIG_BCMDHD_PCIE=y CONFIG_BCMDHD_SDIO=
CONFIG_BCMDHD_USB=` when capturing this variant.
The Platypus primary profile also enables this mode, alongside the other
compatible product selections; the isolated variant is for diagnosis and
does not require an additional CI job.
