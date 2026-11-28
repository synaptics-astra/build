# Periodic Synaptics kernel scan profiles

`ci-profiles.json` is the portable profile catalog. It contains 18
exported defconfigs, each verified by a complete ARM64 `Image modules` build
and a fresh external-defconfig reload with zero resolved-symbol differences.
The catalog records the source defconfig, kernel tree, compiler, release
`DEBUG=` setting, configuration hashes, source revisions and capture evidence.
These are native build and compiler-capture validations; analyzer parsing,
server integration and runtime validation are separate.

The Myna2 coverage snapshot includes `CONFIG_INPUT_FORCEMUTE=m`,
`CONFIG_BERLIN_SCRD=m`, `CONFIG_SYNAPTICS_BT_DEVICE=m`, `CONFIG_SND_SOC_DRT=m`,
`CONFIG_SND_SOC_DCLASS=m`, `CONFIG_SND_SOC_PTRACK=m`,
`CONFIG_GPIO_RESET_CONTROLLER=m` and `CONFIG_TOUCHSCREEN_FT5X06=m`. It requires the
accompanying force-mute header/remove, smartcard class/remove, Bluetooth
GPIO/remove, DRT/DClass compatibility, Ptrack include/buffer-lifecycle,
GPIO reset sysfs/GPIO/remove and FT5X06 I2C/IRQ fixes in the Synaptics driver
checkout.
`ci-profiles.json` records the validated source file hashes and worktree status;
the driver fixes must be included in the CI source revision before using this
snapshot. The Android stock snapshots retain their original peripheral settings.

The Myna2 driver prerequisites are reviewed separately in the Synaptics driver
repository:

| Driver | Gerrit review |
| --- | --- |
| Force-mute | [307175](https://gerrit-sha.synaptics.com/gerrit/307175) |
| Smartcard | [307178](https://gerrit-sha.synaptics.com/gerrit/307178) |
| Bluetooth helper | [307187](https://gerrit-sha.synaptics.com/gerrit/307187) |
| DRT audio | [307193](https://gerrit-sha.synaptics.com/gerrit/307193) |
| DClass audio | [307196](https://gerrit-sha.synaptics.com/gerrit/307196) |
| Ptrack audio | [307199](https://gerrit-sha.synaptics.com/gerrit/307199) |
| GPIO reset | [307205](https://gerrit-sha.synaptics.com/gerrit/307205) |
| FT5X06 touchscreen | [307211](https://gerrit-sha.synaptics.com/gerrit/307211) |

Defconfig directories follow the target kernel: `defconfigs/mainline/` for
`linux_6_12/main` and `defconfigs/android/` for `linux_6_12/android`.
Coverage, compatibility and SDK groups remain catalog metadata.

## SATA scope update (2026-10-20)

SATA is unsupported on current chips and is excluded from this testing plan.
The four broad mainline snapshots now disable `CONFIG_PHY_BERLIN_SATA`;
the other snapshots do not enable it. Retain that setting when regenerating
profiles. Both the upstream and Synaptics Berlin SATA PHY copies are omitted.
The SATA compatibility follow-up is not a prerequisite for these scan jobs.

The capture counts and `validation` hashes below describe the earlier builds.
The four changed profiles record their current defconfig hashes and pending
validation in `configuration_update`. Rebuild and reload them before treating
those historical results as validation of the updated snapshots.

Removing the historically captured SATA source gives a projected scoped total
of **1,014 / 1,345**, with **331 remaining gaps**. This is a scope adjustment,
not a new compiler capture result.

## Recommended periodic matrix

Run the catalog's 16 `recommended_profile_ids` as the periodic baseline.
The seven `coverage` jobs form the foundation. Additional recommended
`compatibility` and `sdk` jobs can run less frequently if CI capacity is
limited. The remaining catalog entries are build-validated alternatives that
added no unique states under the audit's measurement.

The minimum extension is relative to the tested candidates and seven fixed
foundation jobs. It compares compiled Synaptics source paths and CONFIG
dependencies recorded by Kbuild, separately for each kernel, platform and
compiler family. It does not establish exhaustive branch coverage or cover
every possible Kconfig interaction.

The original profile selection is retained after the Myna2 peripheral refresh
and Android DEBUG accounting correction; the configuration-state and
minimum-profile searches have not been repeated for these updates.

| Profile | Group | Compiler | Captured files | Recommended | Exported defconfig |
| --- | --- | --- | ---: | --- | --- |
| `mainline-dolphin` | coverage | GCC 15.2.1 | 603 | yes | [dolphin_klocwork_defconfig](defconfigs/mainline/dolphin_klocwork_defconfig) |
| `mainline-platypus` | coverage | GCC 15.2.1 | 455 | yes | [platypus_klocwork_defconfig](defconfigs/mainline/platypus_klocwork_defconfig) |
| `mainline-myna2` | coverage | GCC 15.2.1 | 575 | yes | [myna2_klocwork_defconfig](defconfigs/mainline/myna2_klocwork_defconfig) |
| `mainline-sl261x` | coverage | GCC 15.2.1 | 547 | yes | [sl261x_klocwork_defconfig](defconfigs/mainline/sl261x_klocwork_defconfig) |
| `android-dolphin` | coverage | Clang r547379 / Rust 1.83 | 330* | yes | [dolphin_a0_b_klocwork_defconfig](defconfigs/android/dolphin_a0_b_klocwork_defconfig) |
| `android-platypus` | coverage | Clang r547379 / Rust 1.83 | 324* | yes | [platypus_b_klocwork_defconfig](defconfigs/android/platypus_b_klocwork_defconfig) |
| `android-sl261x` | coverage | Clang r547379 / Rust 1.83 | 77 | yes | [sl261x_b_klocwork_defconfig](defconfigs/android/sl261x_b_klocwork_defconfig) |
| `mainline-dolphin-core` | compatibility | GCC 15.2.1 | 200 | optional | [dolphin_core_klocwork_defconfig](defconfigs/mainline/dolphin_core_klocwork_defconfig) |
| `mainline-platypus-core` | compatibility | GCC 15.2.1 | 202 | yes | [platypus_core_klocwork_defconfig](defconfigs/mainline/platypus_core_klocwork_defconfig) |
| `mainline-myna2-core` | compatibility | GCC 15.2.1 | 254 | yes | [myna2_core_klocwork_defconfig](defconfigs/mainline/myna2_core_klocwork_defconfig) |
| `mainline-sl261x-core` | compatibility | GCC 15.2.1 | 261 | yes | [sl261x_core_klocwork_defconfig](defconfigs/mainline/sl261x_core_klocwork_defconfig) |
| `mainline-dolphin-sizelimit` | compatibility | GCC 15.2.1 | 534 | yes | [dolphin_sizelimit_klocwork_defconfig](defconfigs/mainline/dolphin_sizelimit_klocwork_defconfig) |
| `mainline-platypus-sizelimit` | compatibility | GCC 15.2.1 | 444 | yes | [platypus_sizelimit_klocwork_defconfig](defconfigs/mainline/platypus_sizelimit_klocwork_defconfig) |
| `mainline-myna2-sizelimit` | compatibility | GCC 15.2.1 | 417 | yes | [myna2_sizelimit_klocwork_defconfig](defconfigs/mainline/myna2_sizelimit_klocwork_defconfig) |
| `mainline-sl261x-sizelimit` | compatibility | GCC 15.2.1 | 466 | yes | [sl261x_sizelimit_klocwork_defconfig](defconfigs/mainline/sl261x_sizelimit_klocwork_defconfig) |
| `android-sdk-dolphin` | sdk | GCC 15.2.1 | 324 | yes | [sdk_dolphin_a0_optee_klocwork_defconfig](defconfigs/android/sdk_dolphin_a0_optee_klocwork_defconfig) |
| `android-sdk-platypus` | sdk | GCC 15.2.1 | 295 | yes | [sdk_platypus_optee_klocwork_defconfig](defconfigs/android/sdk_platypus_optee_klocwork_defconfig) |
| `android-sdk-sl261x` | sdk | Clang r547379 / Rust 1.83 | 77 | optional | [sdk_sl261x_b_optee_klocwork_defconfig](defconfigs/android/sdk_sl261x_b_optee_klocwork_defconfig) |

`mainline-dolphin-core` contributes no additional sampled states beyond the
foundation. `android-sdk-sl261x` likewise adds none for the Synaptics files;
it remains available when the SDK's OP-TEE settings are preferred. These
observations apply to the audited Synaptics scope, not to the whole kernel.

With explicit `DEBUG=`, the foundation and complete matrix account for
1015 of 1,444 shared C/C++ paths, leaving 331 candidates after the common legacy
Mali, Vivante and BCMDHD USB exclusions. Additional configurations matter even
when the source filename was already captured: tracing, media interfaces,
frameworks, compiler and OS-specific headers can differ.

The peripheral refresh adds `input/misc/forcemute.c`,
`soc/berlin/modules/smartcard/scrd.c`,
`soc/berlin/modules/bluetooth/bt_device.c`, `sound/soc/syna/drt.c`,
`sound/soc/syna/dclass.c`, `sound/soc/syna/ptrack.c`, `reset/gpio-reset.c`
and `input/touchscreen/ft5x06/ft5x06_ts.c` to the shared source union, with no
previously captured Myna2 source paths lost. Myna2's full `Image modules`
capture and fresh exported-defconfig reload passed. This does not establish
runtime peripheral support or successful Klocwork analysis.

`*` The historical stock Android counts were 337/331, but those capture
commands did not explicitly set DEBUG. Seven Rogue sources are selected only
under `ifdef DEBUG` and are absent with the explicit `DEBUG=` command below.
The new full Android Dolphin peripheral build captured 332 files: 330 base
files plus the two experimental peripherals. Platypus's 324 is derived by
removing the same seven DEBUG-only files from its historical capture; a fresh
full Platypus rebuild has not been performed for this correction. The catalog
retains historical validation counts and records the explicit-empty estimates
separately. The historical union plus the Myna2 additions is 1022; 1015 is the
accounting adjusted to this guide's explicit-empty setting. No Android
`DEBUG=1` override has been introduced or validated by this update.

## One wrapped make command per job

Run from the SDK root in a clean job environment. CI must provide a unique
`KW_RUN_ID` for every capture. Keep inherited `KCONFIG_CONFIG`,
`KCONFIG_ALLCONFIG`, and `KCONFIG_DEFCONFIG_LIST` unset. Each profile and run
must have a fresh `O=` directory and separate build specification.

Mainline GCC example:

```sh
kwinject --output "$PWD/kwinject-${KW_RUN_ID:?set a unique KW_RUN_ID}-mainline-dolphin.out" \
    make -C "$PWD/linux_6_12/main" \
    O="$PWD/out/kw-${KW_RUN_ID}/mainline-dolphin" \
    KBUILD_ABS_SRCTREE=1 ARCH=arm64 DEBUG= \
    CROSS_COMPILE="$PWD/toolchain/aarch64/gcc-arm-aarch64-linux-gnu-15.2.1/bin/aarch64-none-linux-gnu-" \
    KBUILD_DEFCONFIG="../../../../../build/tools/klocwork/defconfigs/mainline/dolphin_klocwork_defconfig" \
    defconfig Image modules -j8
```

Stock Android Clang/Rust example:

```sh
PATH="$PWD/toolchain/rust/linux-x86/1.83.0/bin:$PWD/toolchain/clang/linux-x86/clang-r547379/bin:$PATH" \
LIBCLANG_PATH="$PWD/toolchain/clang/linux-x86/clang-r547379/lib" \
kwinject --output "$PWD/kwinject-${KW_RUN_ID:?set a unique KW_RUN_ID}-android-dolphin.out" \
    make -C "$PWD/linux_6_12/android" \
    O="$PWD/out/kw-${KW_RUN_ID}/android-dolphin" \
    KBUILD_ABS_SRCTREE=1 ARCH=arm64 DEBUG= LLVM=1 CC=clang \
    CROSS_COMPILE=aarch64-linux-gnu- \
    KBUILD_DEFCONFIG="../../../../../build/tools/klocwork/defconfigs/android/dolphin_a0_b_klocwork_defconfig" \
    defconfig Image modules -j8
```

Use each catalog entry's `kernel`, `kbuild_defconfig` and `toolchain` values.
The SDK-adjusted Android Dolphin/Platypus profiles use GCC; their SL261x
counterpart uses Clang/Rust. Kernel family alone is insufficient to select
the compiler. `mainline-gcc` is the catalog's shared GCC toolchain identifier.

`KBUILD_DEFCONFIG` is relative to the kernel's `arch/arm64/configs`, not the
shell working directory. Keep the generic `defconfig` target. A named
product-defconfig target would overwrite the exported profile, including
the SDK OP-TEE changes already incorporated into its snapshot.
CI does not need a separate Python configuration step.

## Scope and validity decisions

- Preserve product AVIO, GPU IP, ISP and wireless bus selections. The broad
  mainline profiles are compile-only coverage configurations, not deployment
  images; existing platform-specific build exclusions remain documented in
  `configs/build-exclusions.json`.
- Keep `DEBUG=` empty. Rogue WS's ten extra DEBUG objects require matching
  debug headers; supplied platform headers define a release build. A bare
  `DEBUG=1` is not a validated profile.
- Astra wireless Kbuild removes several logging features deliberately. Do
  not force those vendor defines or clear the Astra architecture selection
  merely to include extra files.
- Keep the selected ISP hardware revisions. The other ISP source lists
  describe different IP versions rather than interchangeable feature knobs.
- Retain TZD when Kconfig selects it, notably through OVP, and for Android
  product configurations that require it. Yocto's TZD findings exclusion is
  a reporting decision, not a global configuration override.
- Yocto TrustZone configuration expansion is restricted to OP-TEE. Retain
  TZD for the existing Android SDK configurations; do not add a mainline
  `OPTEE=n` profile for coverage. The kernel-memory VPP fallback experiment
  is also outside the current expansion plan.

## Maintain the snapshots

Regenerate and repeat the build/reload audit when kernel Kconfig, product
defaults, SDK post-defconfig processing, scan fragments or toolchain changes.
Reference hashes describe the validated revisions, not future build results.
Use the source defconfig and toolchain recorded in the catalog.

For the four broad mainline snapshots, use `configure.py --export-defconfigs`
as described in `README.md`. For stock Android and product/core/SPI snapshots,
load the source defconfig into a fresh output tree and export with the
kernel's `savedefconfig` target. For `sdk` entries, also reproduce the
`CONFIG_OPTEE=y` block in `build/module/linux/build.sh` before `olddefconfig`
and `savedefconfig`; the exported snapshot includes those changes so CI can
still use one make command.

For the Myna2 coverage snapshot, also retain `CONFIG_INPUT_FORCEMUTE=m`,
`CONFIG_BERLIN_SCRD=m`, `CONFIG_SYNAPTICS_BT_DEVICE=m`, `CONFIG_SND_SOC_DRT=m`,
`CONFIG_SND_SOC_DCLASS=m`, `CONFIG_SND_SOC_PTRACK=m`,
`CONFIG_GPIO_RESET_CONTROLLER=m` and `CONFIG_TOUCHSCREEN_FT5X06=m` when exporting.
The corresponding obsolete exclusions have been removed from `configs/build-exclusions.json`.

Archive the resolved `.config`, exported defconfig/hash, actual compiler
version, make arguments, kernel/driver revisions and worktree status,
`kwinject` specification, native build status and analyzer status per profile.
Audit object evidence before cleaning or moving output trees. Keep
platform/compiler/kernel contexts distinct during analysis, even when a
dashboard combines their shared source-path coverage.
