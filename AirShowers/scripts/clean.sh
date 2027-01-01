#!/bin/bash

BASE_DIR="$(cd "$(dirname "$0")/.." && pwd)"

for i in `ls "$BASE_DIR"/pdfs/pdf/*.pdf | grep -v 30` ; do
    rm "$i"
done
for i in `ls "$BASE_DIR"/pngs/png/*.png | grep -v 30` ; do
    rm "$i"
done

rm "$BASE_DIR"/*.aux "$BASE_DIR"/*.log "$BASE_DIR"/*~ 2>/dev/null
rm "$BASE_DIR"/simulated/root/*.root 2>/dev/null



