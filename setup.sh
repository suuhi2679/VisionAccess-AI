#!/bin/sh
set -eu
# Install the Chromium browser used by the Playwright website scanner.
python -m playwright install chromium
