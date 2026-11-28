# Bash script: stage 2: build bootflow features

if [ "is${syna_sec_lvl}" = "isgenx" ]; then
  opt_profile="$genx_types"
else
  opt_profile="normal"
fi

opt_bootflow="VERIFIEDBOOT"
opt_bootflow_version=""

bootflow_list=$syna_chip_name/bootflow.list

bootflow_features=$(get_feature_list "$bootflow_list")

printf '%s\n' "$bootflow_features" | while IFS= read -r line; do
  if [ "$syna_flash_type" = "NAND" ] && [ "$line" != "bootflow	AB			n" ]; then
    echo "Skip $line for NAND"
    continue
  fi
  set -- "$1" "$2" $line
  build_and_install_bootflow_feature "$@"
done

# vim: set ai filetype=sh tabstop=2 softtabstop=2 shiftwidth=2 expandtab:
