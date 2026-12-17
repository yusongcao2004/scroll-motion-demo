#!/bin/sh
set -eu

tests=$(CDPATH= cd -- "$(dirname -- "$0")" && pwd -P)
root=${tests%/*}
work=$(mktemp -d)
work=$(CDPATH= cd -- "$work" && pwd -P)
finish() {
    result=$?
    if [ -d "$work/shots" ]; then
        rm -f -- "$work/shots/"*.png || result=1
        rmdir "$work/shots" || result=1
    fi
    rmdir "$work" || result=1
    if [ "$result" -eq 0 ]; then
        echo "SUMMARY: PASS"
    else
        echo "SUMMARY: FAIL"
    fi
    exit "$result"
}
trap finish EXIT
trap 'exit 1' HUP INT TERM
export PYTHONDONTWRITEBYTECODE=1
python=${PYTHON:-python3}

"$python" "$root/tools/check_motion.py"
"$python" "$root/tests/check_page.py"
"$python" -I -B -m unittest discover -s "$tests" -p 'test_*.py'
result=0
diagnostic=$("$python" "$root/tools/check_motion.py" "$root/motion.css" \
    "$root/tests/fixtures/incomplete.css" 2>&1) || result=$?
if [ "$result" -ne 1 ] || [ "$diagnostic" != 'FAIL: .tiles has no reduced-motion rule' ]; then
    printf '%s\n' "$diagnostic" >&2
    echo "FAIL: expected the missing .tiles override to be reported" >&2
    exit 1
fi
echo "PASS: missing .tiles override produced the expected diagnostic and exit 1"

if command -v node >/dev/null 2>&1; then
    node "$root/tests/test_capture.cjs"
    node "$root/tools/capture.cjs" "$work/shots"
else
    echo "SKIP: Node.js is unavailable"
fi
