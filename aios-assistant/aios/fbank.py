"""80-band log-mel filterbank, the same recipe SpeechBrain's ECAPA voice model was trained on
(16 kHz, 25 ms window, 10 ms step, 400-point FFT, Hamming window, dB with 80 dB floor,
mean normalised per utterance). Used only when the speaker model expects features, not raw audio."""
import numpy as np

SR, N_FFT, HOP, N_MELS = 16000, 400, 160, 80


def _hz_to_mel(f):
    return 2595.0 * np.log10(1.0 + f / 700.0)


def _mel_to_hz(m):
    return 700.0 * (10 ** (m / 2595.0) - 1.0)


def _filters():
    mels = np.linspace(_hz_to_mel(0.0), _hz_to_mel(SR / 2), N_MELS + 2)
    hz = _mel_to_hz(mels)
    bins = np.linspace(0, SR / 2, N_FFT // 2 + 1)
    fb = np.zeros((N_MELS, len(bins)), dtype=np.float32)
    for i in range(N_MELS):
        lo, mid, hi = hz[i], hz[i + 1], hz[i + 2]
        up = (bins - lo) / (mid - lo)
        down = (hi - bins) / (hi - mid)
        fb[i] = np.maximum(0, np.minimum(up, down))
    return fb


_FB = _filters()
_WIN = np.hamming(N_FFT + 1)[:-1].astype(np.float32)


def fbank(wav):
    """wav: float32 mono at 16 kHz in [-1, 1]. Returns (frames, 80)."""
    wav = np.asarray(wav, dtype=np.float32)
    pad = N_FFT // 2
    wav = np.pad(wav, (pad, pad), mode="constant")
    n = 1 + (len(wav) - N_FFT) // HOP
    idx = np.arange(N_FFT)[None, :] + HOP * np.arange(n)[:, None]
    frames = wav[idx] * _WIN
    power = np.abs(np.fft.rfft(frames, n=N_FFT)) ** 2
    mel = power @ _FB.T
    db = 10.0 * np.log10(np.maximum(mel, 1e-10))
    db = np.maximum(db, db.max() - 80.0)
    return (db - db.mean(axis=0, keepdims=True)).astype(np.float32)
