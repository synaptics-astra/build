# Board boot debugging

## Establish the board and capture path

Discover the available hardware MCP tools and their schemas for the current
session. Confirm the board through serial output or ADB identity. A relay
response establishes that the control action was requested; verify the
resulting boot mode from the board. Derive serial ports and server topology
from live discovery rather than assuming a particular host operating system.

Record the firmware/kernel version, active configuration, module hashes, and
boot mode before comparing images. For serial access errors mentioning
disconnection or multiple access, check for another terminal using the port.

Do not assume a long serial capture and a reset submitted concurrently will
overlap. A server can serialize them, delaying the reset until capture ends.
Use a combined trigger/capture tool when available, or short sequential
captures with recorded reset request and response timestamps. Establish the
actual trigger point before using a trace for timing. Serial tool responses
can truncate; retain raw output and supplement it with the boot journal and
`dmesg` after the board returns.

For long-running board commands, write output and a completion status to a
private target-side log, then poll that file. Output emitted between UART
captures can be lost; an empty capture does not establish completion.

## Measure a new boot

Read `/proc/sys/kernel/random/boot_id` before the reset and after ADB returns;
require a changed ID and inspect `/proc/uptime` to establish a new boot.
Record the polling interval and first successful response from that boot.
Keep hardware-reset and software-reboot results separate. State whether a
measurement covers reset request to ADB recovery, kernel startup, userspace
startup, or Wi-Fi readiness. Shutdown and firmware time are absent from
Linux userspace timing.

After a software reboot request, `adb_wait_for_device` may return while the
old boot is still shutting down. Allow disconnects and short polling
timeouts within a bounded overall deadline, and require a changed boot ID
before evaluating the new boot. Do not count services stopping during the
old boot's shutdown as new-boot failures. The first successful new-boot
response is a polling-dependent upper bound on readiness; record that limit.

When `systemd-analyze` is unavailable, run these commands on the target:

```sh
systemctl show -p UserspaceTimestampMonotonic -p FinishTimestampMonotonic
systemctl show systemd-modules-load.service \
    -p ExecMainStartTimestampMonotonic -p ExecMainExitTimestampMonotonic
journalctl -b -o short-monotonic --no-pager
dmesg
```

The systemctl timestamp properties above are in microseconds. Subtract
userspace start from finish for systemd userspace startup, and service start
from exit for the module-loading service duration; divide by 1,000,000 for
seconds. Check that properties are present and nonzero and that startup has
finished. These intervals do not establish network readiness. Correlate
driver messages and test the intended interface separately.

For small timing changes, compare candidates in interleaved rounds containing
the baseline and each candidate; rotate their order to reduce time/order
effects. Verify the active configuration on every boot and retain per-boot
observations. Report sample counts, averages and ranges rather than only
the fastest run. Label the first boot after flashing separately if it differs
from subsequent boots.

Measure startup completion, compositor output configuration, ADB shell
availability, NCM carrier and Ethernet addressing separately. A service's
active timestamp is not compositor readiness; an output-enabled log is not
first-frame timing. USB enable/carrier events do not establish shell access
or end-to-end network operation. Measure Wi-Fi association separately when
configured, and report it as unmeasured otherwise.

## Measure RAM use

Record a changed boot ID, uptime, kernel/config and image identity, root mount,
firmware configuration and effective boot arguments for each condition.
Capture `/proc/meminfo`, `/proc/iomem` and the boot memory/reservation messages.
Define whether the number is `MemFree`, `MemAvailable`, or workload headroom;
process RSS totals omit kernel and reserved memory and can double-count shared
pages. Use PSS when attributing shared userspace memory where available.

Measure boot peaks, settled idle and workload peaks separately. Use equivalent
collection tools and comparable post-boot sampling windows, repeat boots and
retain OOM/failure runs. After a successful switch-root, initramfs contents are
normally released; a smaller archive primarily reduces image size and boot
peak requirements. A guest retaining initramfs as its final root is different.

Account for firmware carve-outs separately from Linux-managed RAM. Reusable
CMA is part of managed memory; do not subtract it twice. Record actual CMA and
SWIOTLB sizes and usage/high-water marks when the kernel exposes them. Exercise
storage and each added DMA device; a smaller pool's successful idle boot does
not establish workload capacity. A Linux `mem=` cap does not reproduce a
physically smaller board or remove secure-firmware reservations, and QEMU
pool behavior does not validate hardware DMA requirements.

Estimate application headroom through a representative touched-memory workload
and storage/device activity with an explicit operating margin. Idle free RAM
alone is not a customer application allowance. Keep product-specific numbers
and firmware layouts in the investigation record; keep Yocto profile settings
in the owning layer's guidance.

## Keep focused module experiments reproducible

Match an archived baseline image to the running board using installed module
hashes before modifying it. For an isolated module build, use the matching
kernel configuration, generated headers, `Module.symvers`, and compiler.
Work on copies so the experiment does not overwrite recipe build state.
Compare vermagic, module dependencies, and imported symbols with the baseline;
matching vermagic alone does not establish ABI compatibility.

Before flashing an experimental root filesystem, record its hash, check
filesystem integrity with the appropriate filesystem tool, and determine the
actual target partition from the board's partition table and boot selection.
Keep the baseline available for recovery. After boot, compare installed
module hashes with the intended replacements and inspect the kernel log for
module loading errors. Check device operation as well as improved timing.

Report a focused build and board experiment separately from normal recipe
and image integration. Preserve support for the other configured hardware
variants and identify which still need regression coverage. Keep issue
timings, board addresses, partition numbers, image hashes, and staging paths
in the investigation record rather than this reusable guide.

Record separately which firmware components were built, packaged, written
and boot-tested. An inactive kernel/rootfs test does not exercise the other
boot firmware in a complete flash bundle. Rebuilt or rebased artifacts can
have different payloads; retain the tested archive and hashes and state
which results apply to each revision.
