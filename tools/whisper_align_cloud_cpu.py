#!/usr/bin/env python3
"""Fast parallel CPU faster-whisper word-level transcription on GitHub Actions 4-vCPU runners.
Uses 'small' (int8, vad_filter=True, word_timestamps=True) split across 4 parallel ~20-min chunks
(~5–8 min total for an 81-min devotional film!). Skips if whisper_largev3_{ver}.json exists on Drive.
"""
import argparse
import concurrent.futures
import json
import os
import subprocess
import time
from pathlib import Path
import numpy as np


def run(cmd):
    print(f"$ {cmd}", flush=True)
    subprocess.run(cmd, shell=True, check=True)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--version", required=True, choices=["Version1", "Version2"])
    ap.add_argument("--model", default="small")
    args = ap.parse_args()
    ver = args.version
    t0 = time.time()

    out_list = subprocess.check_output("rclone listremotes", shell=True).decode().splitlines()
    remote = "gdrive" if "gdrive:" in [r.strip() for r in out_list] else out_list[0].strip().rstrip(":")
    gdrive_masters = f"{remote}:GuruKulaDesam/Assets/Devotional_Abhirami_Anthadhi/Masters_1K_Golden"
    work = Path(f"/tmp/whisper_{ver}")
    work.mkdir(parents=True, exist_ok=True)

    # Check if Colab GPU already uploaded large-v3 output!
    existing = subprocess.run(
        f"rclone lsf '{gdrive_masters}/' --include 'whisper_largev3_{ver.lower()}.json'",
        shell=True, capture_output=True, text=True
    ).stdout.strip()
    target_json = work / f"whisper_{ver.lower()}.json"
    if existing:
        print(f"[{ver}] Found existing GPU transcript: {existing} — reusing!", flush=True)
        run(f"rclone copyto '{gdrive_masters}/{existing}' '{target_json}'")
        return

    flac = work / f"{ver}.flac"
    f32 = work / f"{ver}_16k.f32"
    print(f"[{ver}] Pulling {ver} FLAC from Drive...", flush=True)
    run(f"rclone copyto '{gdrive_masters}/Abirami_Anthathi_100_Stanzas_{ver}_Master.flac' '{flac}'")
    run(f"ffmpeg -y -v error -i '{flac}' -ac 1 -ar 16000 -f f32le '{f32}'")
    raw = np.fromfile(str(f32), dtype=np.float32)
    dur = len(raw) / 16000.0
    print(f"[{ver}] Audio loaded: {dur:.1f}s ({dur/60:.2f} min)", flush=True)
    flac.unlink(missing_ok=True)
    f32.unlink(missing_ok=True)

    # Pre-download model once cleanly before parallel chunks
    from faster_whisper import WhisperModel
    print(f"[{ver}] Preloading faster-whisper '{args.model}' (int8)...", flush=True)
    _ = WhisperModel(args.model, device="cpu", compute_type="int8", cpu_threads=4)
    del _

    # Split into 4 ~20-min chunks (10s overlap handled by keeping non-overlap midpoints)
    n_chunks = 4
    chunk_dur = dur / n_chunks
    overlap = 6.0
    jobs = []
    for ci in range(n_chunks):
        s_nom = ci * chunk_dur
        e_nom = (ci + 1) * chunk_dur
        s_pad = max(0.0, s_nom - (overlap if ci > 0 else 0.0))
        e_pad = min(dur, e_nom + (overlap if ci < n_chunks - 1 else 0.0))
        arr = raw[int(s_pad * 16000):int(e_pad * 16000)].copy()
        jobs.append((ci, s_pad, s_nom, e_nom, arr))
    del raw

    def transcribe_chunk(job):
        ci, s_pad, s_nom, e_nom, arr = job
        tc = time.time()
        print(f"  [{ver}] chunk {ci+1}/{n_chunks} start ({s_nom:.0f}..{e_nom:.0f}s)...", flush=True)
        m = WhisperModel(args.model, device="cpu", compute_type="int8", cpu_threads=2)
        segs_iter, _ = m.transcribe(
            arr,
            language="ta",
            task="transcribe",
            vad_filter=False,
            word_timestamps=True,
            beam_size=1,
            condition_on_previous_text=False,
            no_speech_threshold=0.95,
            log_prob_threshold=-2.0,
            compression_ratio_threshold=2.8,
        )
        out = []
        for seg in segs_iter:
            g0 = s_pad + seg.start
            g1 = s_pad + seg.end
            mid = 0.5 * (g0 + g1)
            if mid < s_nom or (ci < n_chunks - 1 and mid >= e_nom):
                continue
            out.append({
                "start": round(g0, 3),
                "end": round(g1, 3),
                "text": seg.text.strip(),
                "words": [
                    {"start": round(s_pad + w.start, 3), "end": round(s_pad + w.end, 3), "word": w.word, "p": round(w.probability, 3)}
                    for w in (seg.words or [])
                ],
            })
        print(f"  [{ver}] chunk {ci+1}/{n_chunks} DONE: {len(out)} segs in {time.time()-tc:.0f}s", flush=True)
        return out

    all_segs = []
    with concurrent.futures.ThreadPoolExecutor(max_workers=2) as ex:
        for chunk_segs in ex.map(transcribe_chunk, jobs):
            all_segs.extend(chunk_segs)
    all_segs.sort(key=lambda s: s["start"])
    print(f"[{ver}] TOTAL_WHISPER_SEGS={len(all_segs)} span={all_segs[0]['start'] if all_segs else 0:.1f}..{all_segs[-1]['end'] if all_segs else 0:.1f}s", flush=True)
    assert len(all_segs) >= 120, f"FATAL: too few Whisper segments ({len(all_segs)}) for {dur/60:.1f}m song!"

    payload = {
        "version": ver,
        "duration": round(dur, 3),
        "model": f"faster-whisper {args.model} int8 (cloud CPU 4-chunk)",
        "segments": all_segs,
    }
    target_json.write_text(json.dumps(payload, ensure_ascii=False, indent=1), encoding="utf-8")
    out_remote = f"{gdrive_masters}/whisper_cloud_{ver.lower()}.json"
    run(f"rclone copyto '{target_json}' '{out_remote}' --drive-use-trash=false")
    print(f"[{ver}] WHISPER_CLOUD_DONE segs={len(all_segs)} elapsed={time.time()-t0:.0f}s -> {out_remote}", flush=True)

    for label, a, b in [("CLIP1_0_65s", 0, 65), ("CLIP2_135_195s", 135, 195), ("CLIP3_2662_2722s", 2662, 2722), ("CLIP4_4752_4822s", 4752, 4822)]:
        print(f"=== {ver} RAW WHISPER {label} ===", flush=True)
        for s in all_segs:
            if s["end"] >= a and s["start"] <= b:
                print(f"  [{s['start']:7.2f} -> {s['end']:7.2f}] {s['text']}", flush=True)


if __name__ == "__main__":
    main()
