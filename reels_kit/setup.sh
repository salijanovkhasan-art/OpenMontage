#!/usr/bin/env bash
# One-time setup for a fresh cloud session: Russian ASR (GigaAM via sherpa-onnx) + python deps.
set -e
cd "$(dirname "$0")/tools"
pip install -q sherpa-onnx soundfile librosa numpy pillow
D=sherpa-onnx-nemo-ctc-giga-am-russian-2024-10-24
if [ ! -d "$D" ]; then
  curl -sL -o giga.tar.bz2 https://github.com/k2-fsa/sherpa-onnx/releases/download/asr-models/$D.tar.bz2
  tar xjf giga.tar.bz2 && rm giga.tar.bz2
fi
echo "ASR ready: python3 reels_kit/tools/asr_seg.py <16k mono wav> 0-12 11-23 ...  (run from reels_kit/tools)"
