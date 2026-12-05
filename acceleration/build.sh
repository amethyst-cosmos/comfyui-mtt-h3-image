#!/usr/bin/env bash
set -euo pipefail
src="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
sdk="${MUSA_HOME:-/usr/local/musa}"
target="${H3_IMAGE_RUNTIME:-/opt/h3-image-runtime}"
mkdir -p "$target"
c++ -O2 -fPIC -shared -I"$sdk/include" "$src/flash_audit.cpp" -ldl -o "$target/flash_audit.so"
"$sdk/bin/mcc" -std=c++17 -O2 -fPIC -shared -I"$sdk/include" "$src/matrix_route.mu" \
    -L"$sdk/lib" -L"$sdk/lib64" -lmublas -lmusart -ldl -o "$target/matrix_route.so"
