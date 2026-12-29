#!/usr/bin/env python3
"""Exports SpeechBrain's ECAPA voice model (speechbrain/spkrec-ecapa-voxceleb, Apache 2.0)
to ONNX for aios-voice, on the build machine. The exported model takes 80-band features
(aios/fbank.py makes them on the user's computer) and gives a 192-number voiceprint.

  pip install speechbrain torch onnx  (in a throwaway venv)
  python3 export-speaker-model.py out.onnx
"""
import sys, tempfile
import torch
from speechbrain.inference.speaker import EncoderClassifier

out = sys.argv[1]
with tempfile.TemporaryDirectory() as d:
    clf = EncoderClassifier.from_hparams(source="speechbrain/spkrec-ecapa-voxceleb", savedir=d, run_opts={"device": "cpu"})
    emb = clf.mods.embedding_model.eval()

    class Wrap(torch.nn.Module):
        def __init__(self, m):
            super().__init__(); self.m = m
        def forward(self, feats):
            return self.m(feats).reshape(feats.shape[0], -1)

    x = torch.randn(1, 300, 80)
    torch.onnx.export(Wrap(emb), (x,), out, input_names=["feats"], output_names=["embedding"],
                      dynamic_axes={"feats": {0: "batch", 1: "frames"}}, opset_version=17)

    # check that our numpy features + the ONNX model agree with SpeechBrain's own pipeline
    import numpy as np, onnxruntime as ort, os
    sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
    from aios.fbank import fbank
    t = np.arange(32000) / 16000
    wav = (0.3 * np.sin(2 * np.pi * 180 * t) + 0.05 * np.random.RandomState(0).randn(len(t))).astype(np.float32)
    ref = clf.encode_batch(torch.from_numpy(wav)[None]).reshape(-1).detach().numpy()
    got = ort.InferenceSession(out).run(None, {"feats": fbank(wav)[None]})[0].reshape(-1)
    cos = float(np.dot(ref, got) / np.linalg.norm(ref) / np.linalg.norm(got))
    print(f"exported {out}; agreement with SpeechBrain: {cos:.4f}")
    if cos < 0.97:
        sys.exit("the features do not match SpeechBrain's closely enough; do not ship this model")
