#!/usr/bin/env bash
set -euo pipefail

vendor=${1:?Pass the isolated vendor stage}
capture=/mnt/d/capture/TB371FC-20261211-CODEX-A17-WIFI
test "$(basename -- "$vendor")" = vendor
case "$(realpath -- "$vendor")" in
    /var/tmp/tb371fc-native-vendor.*/vendor) ;;
    *) echo 'Expected an isolated native vendor stage' >&2; exit 1 ;;
esac
contexts=$(mktemp /var/tmp/tb371fc-native-contexts.XXXXXX)
trap 'rm -- "$contexts"' EXIT
cat "$capture/plat_file_contexts" "$vendor/etc/selinux/vendor_file_contexts" > "$contexts"
python3 -B "$capture/audit-labels.py" "$vendor" "$contexts"
python3 -B "$capture/audit-labels.py" "$vendor"
