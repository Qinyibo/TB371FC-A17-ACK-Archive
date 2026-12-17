#!/usr/bin/env bash
set -euo pipefail
isolate=/var/tmp/tb371fc-251-splash.cqJyne
base=/var/tmp/tb371fc-222-fbe-quota.kgMWlt
actual="$isolate/objects/upper/vmlinux.symvers"
test -s "$actual"
test -s "$base/Module.symvers"
diff -u <(awk '$3 == "vmlinux"' "$base/Module.symvers" | sort) <(sort "$actual")
printf '%s\n' 'Linked vmlinux exported symbol CRCs match the prior boot-tested ACK.'
