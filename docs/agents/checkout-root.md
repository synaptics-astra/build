# Astra SDK working guide

This guide applies to the SDK source checkout. Paths below are relative to
the SDK root. The tracked source of this file is
`build/docs/agents/checkout-root.md`; the SDK manifest installs it as
`AGENTS.md`. Edit the tracked source when updating the guide.

## Find the owning repository and build

The SDK is a `repo` checkout of independent Git repositories. Run
`git -C <changed-file-directory> rev-parse --show-toplevel` and inspect that
repository's status and branch before editing. Nested source directories may
have their own Git histories, including kernel drivers. Keep each lasting
change in the repository that owns it. Generated files and build copies are
not the deliverable.

Determine whether the task uses the standalone SDK Make build or a Yocto
recipe. For Yocto work, locate the active Yocto checkout and read the owning
layer's `AGENTS.md`. Follow its source-discovery and kernel guides when
relevant; do not assume a sibling checkout or a particular layer is present.
Confirm the selected recipe, source revision, and any `devtool` override
before deciding which source tree to edit.

## Standalone configuration and builds

Run standalone Make commands from the SDK root. `build/Makefile.top` provides
`make help`, `make list-defconfigs`, and `make <product>_defconfig`.
Configuration selection writes `out/.config`; inspect the existing product
and configuration before selecting another one. Product defaults live in
`configs/product/<product>/<product>_defconfig`; release builds select
`configs/release/` through `RELEASE=y`.

`build/Makefile` reads `out/.config` and dispatches configured modules.
`build/build.sh` and `build/header.rc` load configuration and toolchain paths.
Output paths come from `CONFIG_SYNA_SDK_*` variables; do not hard-code a
previous build's product directory or host toolchain.

Use `make <module>-show-depends` to inspect dependencies and `make <module>`
for a focused build. `make <module>-rebuild` removes the built stamp and
rebuilds; module build rules can invoke a clean stage. Inspect affected rules
before using clean targets or changing the active configuration. Use a full
image build when the change affects image integration.

For a focused upstream OP-TEE client build, run
`build/module/tee/build_optee_client.sh <product_defconfig>` from the SDK root.
It configures `tee/optee_dev/optee-client/CMakeLists.txt`, which fetches the
release selected by `CONFIG_OPTEE_TAG` and uses the defconfig's
`CONFIG_TOOLCHAIN_TEE` compiler. Staged files are under
`out/<product>/build/tee/optee/optee-client-cmake-project/install-<tag>/usr`.
For OP-TEE test, configure `tee/optee_dev/optee-test` with CMake and the same
`SDK_DEFCONFIG`, then build target `optee_test`. It builds the matching client
first and stages xtest, test TAs, and the plugin under the test build directory's
`install-<tag>` tree. Pass the client build directory with
`OPTEE_CLIENT_BUILD_DIR`; set `OPTEE_TEST_WITH_OPENSSL=ON` and
`OPENSSL_INSTALL_PATH=<target-prefix>` only when target OpenSSL is available.
For OP-TEE examples, configure `tee/optee_dev/optee-examples` with CMake and
the same `SDK_DEFCONFIG`, then build target `optee_examples`. It builds the
matching client first and stages CA binaries, TAs, and plugins under the
examples build directory's `install-<tag>` tree. Pass
`OPTEE_CLIENT_BUILD_DIR` for the client build directory.
The standalone TEE module sources `build/module/tee/script/optee_client.rc`;
for OP-TEE it invokes all three CMake projects and copies their staged files
to the configured SDK sysroot and root filesystem. A configuration without
`CONFIG_OPTEE_TAG` uses the Kconfig default, `4.5.0`.
The upstream 4.5.0 `optee_test` build does not enable `CFG_PKCS11_TA=y`:
doing so leaves `ADBG_EnumTable_CK_RV` and `ADBG_Suite_pkcs11` undefined at
the xtest link step. The older vendored test build requested that option.

Derive image variants from the selected configuration, including supported
`CONFIG_IMAGE_*` choices. Preserve supported combinations and report an
unsupported choice explicitly rather than generating a universal matrix.

## Shell and troubleshooting guidance

Keep new SDK helpers and scripts called by BitBake portable under `/bin/sh`.
Existing Bash entry points such as `build/build.sh` and `build/header.rc`
still contain Bash syntax; inspect the actual caller before changing an
interpreter. Do not introduce a Bash dependency to hide a portability defect.

Use the focused skills when relevant:

- `build/agent-skills/sdk-shell-portability/SKILL.md` for shell conversions,
  callers, sourced fragments, symlinks, and generated output.
- `build/agent-skills/astra-bitbake-debug/SKILL.md` for task failures,
  effective metadata, sysroots, packaging, and final source verification.

For recipe and layer reviews, read the recipe review skill in the owning
Yocto layer when available. Keep metadata review guidance with that layer.

For board boot timing, RAM measurement, serial capture and focused module
experiments, read
`build/docs/agents/board-boot-debug.md`.

## Review and report

Validate the affected module or recipe in the intended configuration and
review the diff in every changed repository. Report the product or machine,
build directory, target, source revision, commands run, and any unverified
integration behavior. For Gerrit commits, use a concise subject, wrap the
body at 72 columns, and retain exactly one `Change-Id` footer; inspect the
final message after the commit hook runs.

Keep customer guidance suitable for publication. Internal source mappings
and release procedures belong in internal guidance; credentials and signing
key material must not appear in agent documentation or diagnostic reports.

## Improve guidance and skills as you work

When a task reveals a verified, reusable fact that would save another
engineer time, capture it in the owning repository's agent guidance or skill.
Keep brief SDK rules in `build/docs/agents/checkout-root.md` and update the
relevant workflow under `build/agent-skills/` when the finding improves a
skill. Keep longer SDK procedures in `build/docs/agents/` and link them from
the guide or skill. Put Yocto metadata guidance in the owning layer.

Edit tracked originals, including the source of this guide, rather than
the installed root `AGENTS.md`. Keep changes
focused on the discovery and include the command, metadata, or observed
behavior that verified it. Add a new skill only when a distinct reusable
workflow needs one. Do not record one-off logs, local paths, credentials,
or unverified guesses. Preserve customer and internal guidance boundaries.

If the finding is clear, make the guidance or skill edit with the task and
point it out for review. If it needs the engineer's confirmation, propose
one concrete change and target file, then ask for the missing detail. Skip
the prompt when the task yielded nothing reusable.
