# AIOS built-in AI

Everything runs on the computer. Nothing is sent to the internet: the AI service and the voice
assistant run with no network at all (systemd PrivateNetwork=yes, IPAddressDeny=any).

## Parts

- **aiosd** (system service, `aios/daemon.py`): owns the model. Starts llama.cpp's `llama-server`
  on the first question inside its own empty network namespace, unloads it after 5 idle minutes,
  checks the model's SHA-256 before loading, refuses to start if free memory is too low.
  Runs as its own user `aiosd`, cannot read home folders, has a memory ceiling (3.5 GB on 8 GB
  machines, set by `aiosd-limits` from installed RAM), low CPU and IO priority.
  `systemd-analyze security` scores it 0.6 SAFE. D-Bus: `org.aios.Assistant1` on the system bus
  (Ask / Cancel / Status / Unload, signals Chunk / Finished / Failed).
- **aios** command (`aios/cli.py`): `aios ask`, `aios explain 'cmd'`, `make 2>&1 | aios why`,
  `aios suggest "task"`, `aios summarize FILE`, `aios status`. In bash: Ctrl+Alt+E explains the
  line being typed, Ctrl+Alt+A turns a description into a command on the line (not run).
- **AIOS Assistant** window (`aios/window.py`, GTK 4 + libadwaita): chat, explain, summarize a
  file, settings, voice match setup, voice action log. Super+I opens it. Commands in answers have
  Copy, Explain and Run in Terminal; running always asks first and shows the command in a terminal.
- **Top bar search** (`aios/search_provider.py`): typing in GNOME's search offers "Ask the
  assistant" and, for commands, "Explain this command". The model is not run while typing.
- **aios-voice** (user service, `aios/voice.py`, `aios/intents.py`): Super+Alt+Space, speak,
  then: voice match (ECAPA voiceprint, cosine similarity, threshold set from the owner's own
  enrolment) → replay check → TinyASR speech to text (Uzbek or Turkmen model, about 46 MB in memory, 0.3 s here with model load) → local command rules (Khorezmian,
  Uzbek, Turkmen), then the model for anything else → action → spoken reply (espeak-ng now,
  Piper voices when trained) → log line in `~/.local/state/aios/voice-log.jsonl`.
  The voiceprint is AES-GCM encrypted with a key in the login keyring.

## Action levels for voice

- Everyday (voice match): open apps, volume, media, settings panels, questions.
- Personal (voice match + unlocked screen + a click): any command. It is shown in the
  assistant window with Run in Terminal; voice never runs it.
- Protected (never by voice): passwords, sudo, deleting, firewall, encryption, attack tools,
  the voiceprint. A word check on what was heard enforces this even if the model reads it otherwise.
- Locked screen: questions only.

## Models (build/fetch-models.sh, checked by SHA-256 twice)

| Model | Size | Licence | Use |
|---|---|---|---|
| Gemma 4 E2B it, Q4_0 (ggml-org) | ~2.9 GB | Apache 2.0 | default on 8 GB |
| Gemma 4 E4B it, Q4_0 (`--with-e4b`) | ~5 GB | Apache 2.0 | picked on 12 GB and more |
| TinyASR uz and tk packs (Telegram) + Silero VAD | ~35 MB each | GPL-3.0-or-later, VAD MIT | speech to text |
| SpeechBrain ECAPA, exported to ONNX | ~80 MB | Apache 2.0 | voice match |

`build/build-runtime.sh` builds llama.cpp and TinyASR (with `asr/aios-asr.c`, our front end) from source (all x86-64 levels, Vulkan
optional) and bundles ONNX Runtime. `build/export-speaker-model.py` exports the voice model and
refuses to ship it unless it agrees with SpeechBrain's own output.

## Tests here

`tests/run-tests.sh` runs aiosd and the aios command against a stand-in model server on a
private bus: streaming answers, alphabet fixing (oʻ → ö, sh → ş, code untouched), JSON intents,
damaged-model refusal. Voiceprint encryption, the feature pipeline and command levels were
checked separately. aios-asr was built against TinyASR here and runs both packs (no speech sample was reachable to
check accuracy). Not checked here: the GTK window (no GTK on this machine), real models,
microphone, real voice-match accuracy, Khorezmian recognition with the Uzbek model.
