#!/bin/sh
# Downloads the AI models for AIOS on the build machine and writes manifest.json with each
# file's SHA-256. The checksum is taken from Hugging Face's own record of the file, and the
# download is checked against it before it is kept. aiosd and aios-voice check it again on
# the user's computer before loading a model.
#
#   OUT=dir ./fetch-models.sh [--with-e4b] [--prebuilt-speaker]
#
# Models (all open licences):
#   gemma-4-E2B-it Q4_0  (~2.9 GB, Apache 2.0)  ggml-org/gemma-4-E2B-it-GGUF   default, 8 GB machines
#   gemma-4-E4B-it Q4_0  (optional, Apache 2.0) ggml-org/gemma-4-e4b-it-GGUF   12 GB and more
#   TinyASR uz and tk    (~35 MB each, GPL-3.0) TelegramMessenger/TinyASR      speech to text (+ Silero VAD, MIT)
#   ECAPA speaker model  (~80 MB, Apache 2.0)   speechbrain/spkrec-ecapa-voxceleb, exported to ONNX by export-speaker-model.py
set -eu
OUT=${OUT:-$(pwd)/models}
WITH_E4B=0; PREBUILT_SPK=0
for a in "$@"; do case "$a" in --with-e4b) WITH_E4B=1;; --prebuilt-speaker) PREBUILT_SPK=1;; esac; done
mkdir -p "$OUT"
HF=https://huggingface.co

# hf_pick REPO PATTERN -> "path sha256 size" of the first file whose name matches PATTERN
hf_pick() {
    curl -fsSL "$HF/api/models/$1/tree/main" | python3 -c '
import json, re, sys
pat = re.compile(sys.argv[1], re.I)
for f in json.load(sys.stdin):
    if f.get("type") == "file" and pat.search(f["path"]) and "lfs" in f:
        print(f["path"], f["lfs"]["oid"], f["lfs"]["size"]); break' "$2"
}

hf_tree() { curl -fsSL "$HF/api/models/$1/tree/main${2:+/$2}"; }
# fetch REPO PATTERN [DIR] -> downloads into $OUT, verifies, prints "file sha256 size"
fetch() {
    set -- $(hf_tree "$1" "${3:-}" | python3 -c '
import json, re, sys
pat = re.compile(sys.argv[1], re.I)
for f in json.load(sys.stdin):
    if f.get("type") == "file" and pat.search(f["path"].split("/")[-1]) and "lfs" in f:
        print(f["path"], f["lfs"]["oid"], f["lfs"]["size"]); break' "$2") "$1"
    [ -n "${1:-}" ] || { echo "no file matching in $4" >&2; exit 1; }
    path=$1; sha=$2; size=$3; repo=$4; name=$(basename "$path")
    if [ ! -f "$OUT/$name" ] || [ "$(sha256sum "$OUT/$name" | cut -d' ' -f1)" != "$sha" ]; then
        curl -fL --retry 3 -o "$OUT/$name.part" "$HF/$repo/resolve/main/$path"
        [ "$(sha256sum "$OUT/$name.part" | cut -d' ' -f1)" = "$sha" ] || { echo "checksum mismatch: $name" >&2; rm -f "$OUT/$name.part"; exit 1; }
        mv "$OUT/$name.part" "$OUT/$name"
    fi
    echo "$name $sha $size"
}

set -- $(fetch ggml-org/gemma-4-E2B-it-GGUF '^(?!.*mtp).*q4_0\.gguf$'); E2B="$1 $2 $3"
E4B=""
[ "$WITH_E4B" = 1 ] && { set -- $(fetch ggml-org/gemma-4-e4b-it-GGUF '^(?!.*mtp).*q4_0\.gguf$'); E4B="$1 $2 $3"; }
# TinyASR packs come gzipped; keep the unpacked file and its own SHA-256
unpack() { gzip -dc "$OUT/$1" > "$OUT/${1%.gz}"; f="${1%.gz}"; echo "$f $(sha256sum "$OUT/$f" | cut -d' ' -f1) $(stat -c %s "$OUT/$f")"; }
set -- $(fetch TelegramMessenger/TinyASR '^uz\.tzf\.gz$' models); ASR_UZ=$(unpack "$1")
set -- $(fetch TelegramMessenger/TinyASR '^tk\.tzf\.gz$' models); ASR_TK=$(unpack "$1")
set -- $(fetch TelegramMessenger/TinyASR '^silero_vad\.onnx\.gz$' models); VAD=$(unpack "$1")

if [ "$PREBUILT_SPK" = 1 ]; then
    set -- $(fetch astrolabos/ecapa-tdnn '^ecapa_tdnn\.onnx$'); SPK="$1 $2 $3"
else
    python3 "$(dirname "$0")/export-speaker-model.py" "$OUT/aios-speaker-ecapa.onnx"
    f="$OUT/aios-speaker-ecapa.onnx"; SPK="aios-speaker-ecapa.onnx $(sha256sum "$f" | cut -d' ' -f1) $(stat -c %s "$f")"
fi

python3 - "$OUT" "$E2B" "$E4B" "$ASR_UZ" "$ASR_TK" "$VAD" "$SPK" <<'PY'
import json, sys
out, e2b, e4b, asr_uz, asr_tk, vad, spk = sys.argv[1:]
def rec(s, **kw):
    f, sha, size = s.split()
    return dict(file=f, sha256=sha, size=int(size), **kw)
llm = [rec(e2b, name="gemma-4-e2b", label="Gemma 4 E2B", min_ram_gb=0, ram_mb=3200, licence="Apache-2.0")]
if e4b:
    llm.append(rec(e4b, name="gemma-4-e4b", label="Gemma 4 E4B", min_ram_gb=12, ram_mb=5200, licence="Apache-2.0"))
man = {"llm": llm,
       "asr": [rec(asr_uz, lang="uz", name="tinyasr-uz", licence="GPL-3.0-or-later"),
               rec(asr_tk, lang="tk", name="tinyasr-tk", licence="GPL-3.0-or-later")],
       "vad": rec(vad, name="silero-vad", licence="MIT"),
       "speaker": rec(spk, name="ecapa-voxceleb", licence="Apache-2.0")}
json.dump(man, open(out + "/manifest.json", "w"), indent=1)
print(json.dumps(man, indent=1))
PY
