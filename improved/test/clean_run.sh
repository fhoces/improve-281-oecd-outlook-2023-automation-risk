#!/bin/sh
# Runs the code from a clean copy and compares the outputs with those on file. Usage: sh test/clean_run.sh <python> (from the top folder)
set -e
T=$(mktemp -d); cp -R code "$T/code"
"$1" -I "$T/code/run_all.py" inputs "$T/out" > /dev/null
"$1" -I "$T/code/diagnostics.py" inputs "$T/out" > /dev/null
for f in checks.txt occupations.tsv diagnostics.txt; do cmp "$T/out/$f" "out/$f" && echo "$f the same"; done
