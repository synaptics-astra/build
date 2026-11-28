# Bash script: stage 2: build hwinit features

if [ "is${syna_sec_lvl}" = "isgenx" ]; then
  opt_profile=$genx_types
else
  opt_profile="normal"
fi

opt_bootflow="VERIFIEDBOOT"
opt_bootflow_version=""

hwinit_features=$(get_feature_list $syna_chip_name/hwinit.list)

if [ "${CONFIG_PREBOOT_DDR_4_SLOT}" = "y" ]; then
  hwinit_features=$(printf '%s\n' "$hwinit_features" | awk \
    -v ddr_type="${CONFIG_PREBOOT_DDR_TYPE}" \
    -v memory_size="${CONFIG_PREBOOT_MEMORY_SIZE}" \
    -v memory_speed="${CONFIG_PREBOOT_MEMORY_SPEED}" \
    -v memory_variant="${CONFIG_PREBOOT_MEMORY_VARIANT}" \
    '$2 == ddr_type && $3 == memory_size && $4 == memory_speed && $6 == memory_variant')
  if [ -z "$hwinit_features" ]; then
    echo "DDR four-slot mode: no hwinit feature matches the product DDR configuration" >&2
    exit 1
  fi
fi

echo "$hwinit_features"

echo "$hwinit_features" | while read -r line; do
  build_and_install_hwinit_feature $1 $2 ${line}
done

# vim: set ai filetype=sh tabstop=2 softtabstop=2 shiftwidth=2 expandtab:
