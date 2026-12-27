#!/usr/bin/env bash
set -euo pipefail

echo "=== 1. Setting up Python environment with uv ==="
if ! command -v uv >/dev/null 2>&1; then
  echo "Error: 'uv' is not installed. Install it via: curl -LsSf https://astral.sh/uv/install.sh | sh"
  exit 1
fi

uv venv .venv --python 3.12
uv pip install --python .venv/bin/python -r requirements.txt

echo "=== 2. Verifying Python music theory & MIDI libraries ==="
.venv/bin/python -c "import music21, mingus, mido, pretty_midi, pronouncing; print('Python music libraries OK')"

echo "=== 3. Installing Mintlify frontend package (abcjs) ==="
if [ -f "package.json" ]; then
  npm install abcjs
else
  npm init -y >/dev/null 2>&1
  npm install abcjs
fi

echo "=== 4. Creating asset directories ==="
mkdir -p public/midi public/images public/audio

echo "=== Setup complete! ==="
echo "Run 'npx mint dev' to preview your course or launch 'claude' to start building."
