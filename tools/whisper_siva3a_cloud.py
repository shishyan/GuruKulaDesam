#!/usr/bin/env python3
"""Transcribe Namachivaya_Vaazhga_3A_Golden.flac (27.8 min) via faster-whisper small (int8, vad_filter=False)."""
import concurrent.futures
import json
import subprocess
import time
from pathlib import Path
import numpy as np

def main():
    t0 = time.time()
    gdrive_dir = "gdrive:GuruKulaDesam/Assets/Devotional_Siva_Puranam_2027/Namachivaya_Vaazhga_3A_Golden"
    flac = Path("/tmp/siva3a.flac")
    f32 = Path("/tmp/siva3a_16k.f32")
    subprocess.run(f"rclone copyto '{gdrive_dir}/Namachivaya_Vaazhga_3A_Golden.flac' '{flac}'", shell=True, check=True)
    subprocess.run(f"ffmpeg -y -v error -i '{flac}' -ac 1 -ar 16000 -f f32le '{f32}'", shell=True, check=True)
    raw = np.fromfile(str(f32), dtype=np.float32)
    dur = len(raw) / 16000.0
    print(f"Loaded audio: {dur:.2f}s ({dur/60:.2f} min)", flush=True)
    flac.unlink(missing_ok=True)
    f32.unlink(missing_ok=True)

    from faster_whisper import WhisperModel
    _ = WhisperModel("small", device="cpu", compute_type="int8", cpu_threads=4)
    del _

    n_chunks = 4
    cd = dur / n_chunks
    ov = 6.0
    jobs = []
    for ci in range(n_chunks):
        s0, e0 = ci * cd, (ci + 1) * cd
        sp, ep = max(0.0, s0 - (ov if ci > 0 else 0.0)), min(dur, e0 + (ov if ci < n_chunks - 1 else 0.0))
        jobs.append((ci, sp, s0, e0, raw[int(sp * 16000):int(ep * 16000)].copy()))
    del raw

    def work(job):
        ci, sp, s0, e0, arr = job
        tc = time.time()
        m = WhisperModel("small", device="cpu", compute_type="int8", cpu_threads=2)
        it, _ = m.transcribe(
            arr, language="ta", task="transcribe",
            vad_filter=False, word_timestamps=True, beam_size=1,
            condition_on_previous_text=False,
            no_speech_threshold=0.95, log_prob_threshold=-2.0, compression_ratio_threshold=2.8,
        )
        out = []
        for s in it:
            g0, g1 = sp + s.start, sp + s.end
            mid = 0.5 * (g0 + g1)
            if mid < s0 or (ci < n_chunks - 1 and mid >= e0):
                continue
            out.append({
                "start": round(g0, 3), "end": round(g1, 3), "text": s.text.strip(),
                "words": [{"start": round(sp + w.start, 3), "end": round(sp + w.end, 3), "word": w.word, "p": round(w.probability, 3)} for w in (s.words or [])]
            })
        print(f"chunk {ci+1}/{n_chunks}: {len(out)} segs in {time.time()-tc:.0f}s", flush=True)
        return out

    all_segs = []
    with concurrent.futures.ThreadPoolExecutor(max_workers=2) as ex:
        for cs in ex.map(work, jobs):
            all_segs.extend(cs)
    all_segs.sort(key=lambda x: x["start"])
    out_j = Path("/tmp/whisper_siva3a_golden.json")
    out_j.write_text(json.dumps({"duration": round(dur, 3), "segments": all_segs}, ensure_ascii=False, indent=1), encoding="utf-8")
    subprocess.run(f"rclone copyto '{out_j}' '{gdrive_dir}/whisper_siva3a_golden.json' --drive-use-trash=false", shell=True, check=True)
    print(f"WHISPER_SIVA3A_DONE segs={len(all_segs)} elapsed={time.time()-t0:.0f}s", flush=True)

if __name__ == "__main__":
    main()
