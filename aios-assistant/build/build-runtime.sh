#!/bin/sh
# Builds the AI engines from source on the build machine into /usr/lib/aios/runtime:
# llama.cpp (llama-server), TinyASR with aios-asr (speech to text) and the ONNX Runtime Python module. CPU code is built for every x86-64
# level and picked at run time, so one ISO runs well on old and new processors.
#   DESTDIR=staging LLAMA_TAG=bNNNN TINYASR_REF=<tag or branch> VULKAN=1 ./build-runtime.sh   (needs cargo)
set -eu
DESTDIR=${DESTDIR:-$(pwd)/runtime-root}
PREFIX=/usr/lib/aios/runtime
WORK=$(mktemp -d)
latest() { curl -fsSL "https://api.github.com/repos/$1/releases/latest" | python3 -c 'import json,sys;print(json.load(sys.stdin)["tag_name"])'; }
LLAMA_TAG=${LLAMA_TAG:-$(latest ggml-org/llama.cpp)}
GPU=""; [ "${VULKAN:-0}" = 1 ] && GPU="-DGGML_VULKAN=ON"
common="-DCMAKE_BUILD_TYPE=Release -DCMAKE_INSTALL_PREFIX=$PREFIX -DCMAKE_INSTALL_RPATH=$PREFIX/lib -DBUILD_SHARED_LIBS=ON \
        -DGGML_NATIVE=OFF -DGGML_BACKEND_DL=ON -DGGML_CPU_ALL_VARIANTS=ON $GPU"
git clone --depth 1 --branch "$LLAMA_TAG" https://github.com/ggml-org/llama.cpp "$WORK/llama"
cmake -S "$WORK/llama" -B "$WORK/llama/b" $common -DLLAMA_CURL=OFF -DLLAMA_BUILD_TESTS=OFF -DLLAMA_BUILD_EXAMPLES=OFF -DLLAMA_BUILD_SERVER=ON
cmake --build "$WORK/llama/b" -j"$(nproc)" --target llama-server
# TinyASR (Telegram, GPL-3.0-or-later): speech to text for Uzbek and Turkmen; aios-asr is our small front end.
git clone --depth 1 ${TINYASR_REF:+--branch "$TINYASR_REF"} https://github.com/dkaraush/tinyasr "$WORK/tinyasr"
( cd "$WORK/tinyasr" && cargo build --release --features c-api )
TINYASR_COMMIT=$(git -C "$WORK/tinyasr" rev-parse --short HEAD)
gcc -O2 -I"$WORK/tinyasr/include" "$(dirname "$0")/../asr/aios-asr.c" "$WORK/tinyasr/target/release/libtinyasr.a" \
    -lpthread -ldl -lm -o "$WORK/aios-asr"
mkdir -p "$DESTDIR$PREFIX/bin" "$DESTDIR$PREFIX/lib"
cp "$WORK/llama/b/bin/llama-server" "$WORK/aios-asr" "$DESTDIR$PREFIX/bin/"
find "$WORK/llama/b" -name '*.so*' -exec cp -P {} "$DESTDIR$PREFIX/lib/" \;
printf 'llama.cpp %s\ntinyasr %s\n' "$LLAMA_TAG" "$TINYASR_COMMIT" > "$DESTDIR$PREFIX/VERSIONS"
cp "$WORK/llama/LICENSE" "$DESTDIR$PREFIX/LICENSE.llama.cpp"; cp "$WORK/tinyasr/LICENSE" "$DESTDIR$PREFIX/LICENSE.tinyasr"
# ONNX Runtime (MIT) for voice match, from its official wheel; it needs only numpy from Debian.
PYV=$(python3 -c 'import sys;print(f"{sys.version_info[0]}{sys.version_info[1]}")')
python3 -m pip download --no-deps --only-binary :all: --python-version "$PYV" --platform manylinux_2_27_x86_64 -d "$WORK/whl" onnxruntime
mkdir -p "$DESTDIR/usr/lib/aios/python"
python3 -m zipfile -e "$WORK"/whl/onnxruntime-*.whl "$DESTDIR/usr/lib/aios/python/"
python3 -c "import sys;sys.path.insert(0,'$DESTDIR/usr/lib/aios/python');import onnxruntime;print('onnxruntime',onnxruntime.__version__)" >> "$DESTDIR$PREFIX/VERSIONS"
rm -rf "$WORK"
echo "runtime built: llama.cpp $LLAMA_TAG, tinyasr $TINYASR_COMMIT"
