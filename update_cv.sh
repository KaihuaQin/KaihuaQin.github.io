#!/bin/bash
# Pull the CV from Overleaf, refresh its Google Scholar numbers, compile it, and update cv.pdf.
#
#   ./update_cv.sh             pull, refresh, compile, update cv.pdf
#   ./update_cv.sh --no-pull   compile the local copy as it is
#
# The LaTeX source lives in cv/, a separate clone of the Overleaf project that
# this repository ignores. To set it up on another computer:
#   git clone <Git URL from the Overleaf project's menu> cv
set -euo pipefail
cd "$(dirname "$0")"

root=$PWD
out=$root/build/cv
bin=$root/build/bin

fail() { echo "$1" >&2; exit 1; }

[ -d cv/.git ] || fail "No CV source in cv/. See the top of update_cv.sh for how to set it up."
command -v latexmk >/dev/null || fail "latexmk not found: install MacTeX or TeX Live."

case "${1:-}" in
  "")
    git -C cv pull --ff-only
    python3 -B update_scholar.py
    ;;
  --no-pull) ;;
  *) fail "Usage: ./update_cv.sh [--no-pull]" ;;
esac

mkdir -p "$out" "$bin"

# On recent macOS, TeX Live's universal biber cannot unpack itself (it calls lipo
# with options that no longer exist). A copy for this Mac's processor alone works.
if ! biber --version >/dev/null 2>&1; then
  original=$(command -v biber) || fail "biber not found: install MacTeX or TeX Live."
  if [ ! -x "$bin/biber" ] || [ "$original" -nt "$bin/biber" ]; then
    lipo "$original" -thin "$(uname -m)" -o "$bin/biber"
    chmod +x "$bin/biber"
  fi
  export PATH="$bin:$PATH"
  biber --version >/dev/null || fail "biber does not run on this computer."
fi

# Dates the PDF by the last CV commit, so compiling the same source again gives the same file
SOURCE_DATE_EPOCH=$(git -C cv log -1 --format=%ct)
export SOURCE_DATE_EPOCH

if ! (cd cv && latexmk -pdf -interaction=nonstopmode -halt-on-error -file-line-error \
      -outdir="$out" main.tex) >"$out/build.txt" 2>&1; then
  grep -E '^[^ ]+:[0-9]+: |^! |ERROR' "$out/build.txt" | head -10 >&2 || true
  fail "The CV did not compile, so cv.pdf was left alone. Full output: build/cv/build.txt"
fi

if cmp -s "$out/main.pdf" cv.pdf; then
  echo "cv.pdf is already up to date."
else
  cp "$out/main.pdf" cv.pdf
  echo "Updated cv.pdf."
fi
