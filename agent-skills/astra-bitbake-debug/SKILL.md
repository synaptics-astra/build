---
name: astra-bitbake-debug
description: Diagnose Astra Yocto task failures, initialization stalls, and missing SDK build artifacts from logs, generated task scripts, effective variables, sysroots, and package data. Standalone Make failures use the SDK build guide.
---

# Astra BitBake failure triage

Locate the active Yocto build and read the selected layer's `AGENTS.md` and
source-discovery guide. Use its customer or internal workflow as appropriate.
For kernel or nested driver patches, read its kernel guide before editing.
Keep internal source mappings and release details in internal documentation.

## Establish evidence

Identify the recipe, task, first causal error, `MACHINE`, release, and enabled
layers. Inspect both `temp/log.do_<task>` and `temp/run.do_<task>` using the
effective `WORKDIR`; do not reuse an old work path. The task script shows
the interpreter, environment, commands, and SDK configuration actually used.

From an initialized build shell, useful discovery commands are:

```sh
bitbake-layers show-layers
bitbake-layers show-recipes <recipe>
bitbake-layers show-appends
bitbake-getvar -r <recipe> FILE
bitbake-getvar -r <recipe> SRC_URI
bitbake-getvar -r <recipe> SRCREV
bitbake-getvar -r <recipe> S
bitbake-getvar -r <recipe> B
bitbake-getvar -r <recipe> WORKDIR
bitbake-getvar -r <recipe> DEPLOY_DIR_IMAGE
devtool status
```

On a build without an initialized devtool workspace, even `devtool status`
can create the workspace layer and add it to `conf/bblayers.conf`. Inspect
the configuration before and after discovery; preserve existing workspace
content and remove only changes introduced by the diagnostic session.

Inspect recipe includes and matching appends. Use `bitbake -e <recipe>` for
assignment history or if the release lacks `bitbake-getvar`. Keep full
environment dumps local; report only relevant values with secrets removed.
For multiple Git sources, inspect named revisions and unpack destinations.
Find the owning Git root of each changed file. A temporary `tmp/work` edit
is diagnostic evidence, not a lasting source fix.

Locate deploy artifacts through the effective `DEPLOY_DIR_IMAGE`, following
symlinks and inspecting the recipe's deploy task when needed. A configured
`TMPDIR` or `DEPLOY_DIR` can place outputs outside the build directory.
An empty guessed `build/tmp/deploy` path does not establish deploy failure.
For a candidate build, confirm the effective source contains the change and
trace the compiled outputs into the packaged artifact; timestamps alone do
not establish candidate contents.

## Choose the next investigation

- Fetch/unpack: check source URL, branch, revision, checksums, mirrors,
  download cache, and the actual source directory layout.
- Patch: check owning repository, patch order, relative paths, strip level,
  fuzz, and supported nested patch handling before regenerating a patch.
- Configure/compile: inspect the first failing command, compiler and sysroot,
  generated prerequisites, native tool dependencies, and SDK config. A sh
  error such as `source: not found` calls for interpreter/caller inspection
  and the SDK shell portability skill.
- Install/package/QA: inspect `${D}`, package splits, runtime dependencies,
  and installed paths. Fix the cause before considering QA suppression.
- Rootfs/image: distinguish recipe names from package names; use
  `oe-pkgdata-util` and the image manifest to trace content. Check configured
  image variants and deploy artifacts before investigating board boot.

Avoid deleting shared `DL_DIR` or `SSTATE_DIR`, or running broad cleans as
an initial diagnosis. Preserve the active cache settings. Distinguish a
nested build's `TMPDIR` warning from BitBake's top-level `TMPDIR`; establish
whether the warning causes the task failure before changing either one.

## Stalls before recipe tasks start

If BitBake remains at `Initialising tasks`, establish whether any recipe
task actually started before investigating a task log. Inspect the Cooker
and its worker threads, for example with
`ps -L -p <pid> -o pid,tid,stat,wchan:32,comm`. A main thread waiting in
`do_select` alone does not establish a deadlock. A worker in state `D` with
`rpc_wait_bit_killable` points to an RPC/filesystem wait; inspect the backing
mount and NFS availability before changing recipe metadata.

Check hash-server responsiveness separately if suspected. The initialization
message alone does not implicate hash equivalence; disabling it did not
resolve an observed NFS wait. Keep diagnostic configuration overrides
temporary. Cooker daemon logs can contain the full environment: extract
only relevant lines and redact secrets before sharing them.

Local-file source checksums can traverse large SDK trees, including unused
legacy versions, even when `TMPDIR` is on local disk. Check whether source
files themselves are on NFS. A task-local source snapshot can avoid repeated
remote scans; preserve the selected inputs and keep `SRC_URI`, unpack paths,
`SYNA_SOURCE_PREFIX` and `S` consistent. Changing only the SDK root to a
partial snapshot can also break parsing of unselected recipes whose source
paths must exist. Keep the original checkout unchanged and record the
snapshot's contents and source mappings with the build evidence.

When stopping a diagnostic build, identify processes belonging to that build
and user. Record whether tasks completed: an interrupted initialization run
can exit with status zero without completing recipe tasks. Require a task
summary and evidence for the requested output before reporting build success.

## Firmware packaging and host prerequisites

A full SDK source tree and a release tree can select different packaging
paths. For TEE packaging, inspect the SDK script's `release.sh` selector:
the engineering path can use bundled firmware prebuilts while Yocto has
already staged newly built ATF, OP-TEE and boot parameters. Trace the inputs
actually consumed and compare their hashes with the recipe outputs. Put a
lasting packaging correction in the owning recipe or source repository,
without modifying the original SDK merely to make a build pass.

A minimal target image can still require large host builds such as LLVM,
Rust and Cargo through native signing/cryptography dependencies. Check the
target manifest before attributing these tools to target RAM usage. Inspect
the active generated task script rather than inferring work from task names;
a compiler recipe can perform its bootstrap during `do_install` after an
empty `do_compile` succeeds.

## Deliver a lasting fix

Apply the fix in the owning source repository or layer, then build the
affected recipe from the intended final source and metadata. If a temporary
`devtool` override was used, inspect its changes and preserve the deliverable
before resetting it. Confirm the final build no longer depends on that
override. Escalate to an image build when image contents or integration are
affected.

Report the cause with supporting log/metadata evidence, the changed source
or metadata, and the actual validation result including build directory,
machine, recipe/task, and source revision. Distinguish a proposed validation
command from a command that completed successfully.
