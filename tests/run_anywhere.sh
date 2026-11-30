#!/bin/sh
# Known-answer test for --match-anywhere: the find headlines, copy lines and summary lines of four C1 runs (one with 2-D sparks) must equal
# tests/anywhere_expected.txt, and tests/check_moved.py must pass on the two smaller runs.
# usage: sh tests/run_anywhere.sh [--update]   (run from the repo root)
cd "$(dirname "$0")/.." || exit 1
[ -x ./regionspark ] || { echo "build it first: make"; exit 1; }
T=$(mktemp -d); fail=0
run() {  # name rule rle [args]
    n=$1; r=$2; p=$3; shift 3
    ./regionspark --rule "$r" --pattern "$p" --mode C1 --match-anywhere --quiet "$@" > "$T/$n.txt"
    echo "== $n"; grep -E '^(#C find|#C   copies|# summary)' "$T/$n.txt"
}
{
    run life B3/S23 '3o$obo$b2o!'
    run q4i B3/S23-q4i '2b3o$bo3bo$5bo$o2b2o$b2o!'
    run s023 B3/S023 '.o$obo$obo$2o!' --match-survive 3
    run s023_2d B3/S023 '.o$obo$obo$2o!' --sparks '*:0@-1 0@-3 0@-4 0,0@-3 -1,1@-3 -1@-3,0,1@-3'
} > "$T/got.txt"
if [ "$1" = "--update" ]; then cp "$T/got.txt" tests/anywhere_expected.txt; echo "updated"; rm -rf "$T"; exit 0; fi
if cmp -s "$T/got.txt" tests/anywhere_expected.txt; then echo "known answers: IDENTICAL"; else echo "known answers: DIFFER"; diff tests/anywhere_expected.txt "$T/got.txt" | head; fail=1; fi
for c in "B3/S23 life" "B3/S23-q4i q4i"; do
    set -- $c
    r=$(python3 tests/check_moved.py "$1" "$T/$2.txt" | tail -1); echo "$2: $r"
    case "$r" in *"failed 0"*) ;; *) fail=1 ;; esac
done
rm -rf "$T"
exit $fail
