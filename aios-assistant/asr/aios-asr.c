/* aios-asr: speech to text for the AIOS voice assistant, on TinyASR (GPL-3.0-or-later, Telegram).
 * Reads 16 kHz mono 16-bit PCM from a WAV file or stdin, prints the recognised text on one line.
 *   aios-asr -m uz.tzf -v silero_vad.onnx -l uz [-t threads] [-c "context words"] FILE.wav|-
 * Runs fully offline; no network code. */
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <stdint.h>
#include <unistd.h>
#include "tinyasr.h"

static int16_t *read_all(FILE *f, size_t *n) {
    size_t cap = 1 << 20, len = 0;
    uint8_t *b = malloc(cap);
    size_t r;
    while (b && (r = fread(b + len, 1, cap - len, f)) > 0) {
        len += r;
        if (len == cap) { cap *= 2; b = realloc(b, cap); }
    }
    if (!b) return NULL;
    size_t off = 0;
    if (len > 12 && !memcmp(b, "RIFF", 4) && !memcmp(b + 8, "WAVE", 4)) {   /* find the data chunk */
        size_t p = 12;
        while (p + 8 <= len) {
            uint32_t sz = b[p + 4] | b[p + 5] << 8 | b[p + 6] << 16 | (uint32_t)b[p + 7] << 24;
            if (!memcmp(b + p, "data", 4)) { off = p + 8; if (off + sz < len) len = off + sz; break; }
            p += 8 + sz + (sz & 1);
        }
    }
    *n = (len - off) / 2;
    int16_t *s = malloc(*n * 2 + 2);
    memcpy(s, b + off, *n * 2);
    free(b);
    return s;
}

int main(int argc, char **argv) {
    const char *model = NULL, *vad = NULL, *lang = "uz", *ctx = NULL;
    int threads = 0, o;
    while ((o = getopt(argc, argv, "m:v:l:t:c:")) != -1) {
        switch (o) {
        case 'm': model = optarg; break;
        case 'v': vad = optarg; break;
        case 'l': lang = optarg; break;
        case 't': threads = atoi(optarg); break;
        case 'c': ctx = optarg; break;
        default: fprintf(stderr, "usage: aios-asr -m model.tzf -v vad.onnx -l lang [-t n] [-c words] file|-\n"); return 2;
        }
    }
    if (!model || !vad || optind >= argc) { fprintf(stderr, "aios-asr: model, vad and input are needed\n"); return 2; }
    FILE *in = strcmp(argv[optind], "-") ? fopen(argv[optind], "rb") : stdin;
    if (!in) { perror(argv[optind]); return 1; }
    size_t n = 0;
    int16_t *pcm16 = read_all(in, &n);
    if (!pcm16) return 1;
    float *pcm = malloc((n + 1) * sizeof(float));
    for (size_t i = 0; i < n; i++) pcm[i] = pcm16[i] / 32768.0f;

    char err[512] = "";
    tinyasr_models *m = tinyasr_load_file(model, vad, err, sizeof err);
    if (!m) { fprintf(stderr, "aios-asr: %s\n", err); return 1; }
    if (threads > 0) tinyasr_set_threads(m, (uint32_t)threads);
    tinyasr_file *f = tinyasr_file_new(m, lang, 0, err, sizeof err);
    if (!f) { fprintf(stderr, "aios-asr: %s\n", err); return 1; }
    if (ctx && *ctx) tinyasr_file_set_context(f, ctx, NULL, NULL, 0);
    tinyasr_file_push(f, pcm, n);
    tinyasr_file_finish(f);
    const char *j;
    while ((j = tinyasr_file_next(f)) != NULL) {
        /* JSON array of {"text","start","end"}: print the text fields, space separated */
        const char *p = j;
        while ((p = strstr(p, "\"text\":\"")) != NULL) {
            p += 8;
            while (*p && *p != '"') {
                if (*p == '\\' && p[1]) { p++; if (*p == 'n') { putchar(' '); p++; continue; } }
                putchar(*p++);
            }
            putchar(' ');
        }
    }
    putchar('\n');
    tinyasr_file_free(f);
    tinyasr_free(m);
    free(pcm); free(pcm16);
    return 0;
}
