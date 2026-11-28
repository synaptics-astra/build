#!/bin/sh
# Configure and build the upstream OP-TEE client CMake project.
set -eu

sdk_root=$(CDPATH= cd -- "$(dirname -- "$0")/../../.." && pwd)
config=${1:-"$sdk_root/configs/product/vs640_a0_suboot_linux_rdk/vs640_a0_suboot_linux_rdk_defconfig"}
case "$config" in
    /*) ;;
    *) config="$sdk_root/$config" ;;
esac

[ -f "$config" ] || {
    echo "Defconfig does not exist: $config" >&2
    exit 1
}

product=$(sed -n 's/^CONFIG_PRODUCT_NAME="\([^"]*\)"$/\1/p' "$config")
[ -n "$product" ] || {
    echo "CONFIG_PRODUCT_NAME is missing from $config" >&2
    exit 1
}

source_dir="$sdk_root/tee/optee_dev/optee-client"
build_dir=${2:-"$sdk_root/out/$product/build/tee/optee/optee-client-cmake-project"}
[ -f "$source_dir/CMakeLists.txt" ] || {
    echo "CMakeLists.txt is missing from $source_dir" >&2
    exit 1
}

cmake -S "$source_dir" -B "$build_dir" -DSDK_DEFCONFIG="$config"
cmake --build "$build_dir" --target optee_client
