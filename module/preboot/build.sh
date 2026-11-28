#! /bin/bash

. build/header.rc

if [ "${clean:-0}" != "1" ] &&
   [ "${CONFIG_PREBOOT_DDR_4_SLOT}" = "y" ] &&
   [ "${CONFIG_GENX_ENABLE}" != "y" ]; then
  echo "ERROR: CONFIG_PREBOOT_DDR_4_SLOT requires CONFIG_GENX_ENABLE=y; non-GenX (including Gen2) preboot builds are not supported" >&2
  exit 1
fi

if [ "is${CONFIG_GENX_MCU}" = "isy" ]; then
  . build/module/preboot/build_preboot_mcu.sh
else
  . build/module/preboot/build_preboot.sh
fi
