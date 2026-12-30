#!/usr/bin/env python3
"""Build ONE-STANZA-AT-A-TIME (4 lines per card) aligned JSON from real Colab Whisper large-v3 transcripts.
HARD RESETS at every single stanza AND every repeated [Chorus] anchor detected in Whisper!
Never smears across instrumental intros or interludes.
Displays ONLY exact written Tamil lyrics from version{1,2}_lyrics.md.
"""
import argparse
import difflib
import json
import re
from pathlib import Path


def norm_ta(s: str) -> str:
    s = re.sub(r"[^அ-ஹ\u0bbe-\u0bcd\u0bd7]", "", s)
    return s.translate(str.maketrans({
        "ள": "ல", "ழ": "ல",
        "ண": "ந", "ன": "ந",
        "ற": "ர",
        "ஆ": "அ", "ஈ": "இ", "ஊ": "உ", "ஏ": "எ", "ஓ": "ஒ",
        "ா": "", "ீ": "ி", "ூ": "ு", "ே": "ெ", "ோ": "ொ",
        "்": "",
    }))


def parse_stanzas_md(md_path: Path):
    text = md_path.read_text(encoding="utf-8")
    stanzas = []
    part = 0
    tag = "Verse"
    lines = []

    def flush():
        nonlocal lines
        if lines:
            stanzas.append({
                "part": part,
                "tag": tag,
                "lines": list(lines),
                "head_norm": norm_ta(lines[0]),
                "tail_norm": norm_ta(lines[-1]),
                "full_norm": norm_ta(" ".join(lines)),
            })
            lines = []

    for raw in text.splitlines():
        ln = raw.strip()
        if not ln or ln.startswith("# "):
            continue
        if ln.startswith("## Part"):
            flush()
            m = re.search(r"Part\s+(\d+)", ln)
            part = int(m.group(1)) if m else part + 1
            continue
        if ln.startswith("[") and ln.endswith("]"):
            flush()
            tag = ln[1:-1].strip()
            continue
        if re.fullmatch(r"[\[\(].*[\]\)]", ln):
            continue
        if re.search(r"[அ-ஹ]", ln):
            lines.append(ln)
    flush()
    return stanzas


def flatten_words(wjson):
    words = []
    for seg in wjson["segments"]:
        sw = seg.get("words") or []
        if sw:
            for w in sw:
                nt = norm_ta(w.get("word", ""))
                if nt:
                    words.append({"start": float(w["start"]), "end": float(w["end"]), "norm": nt})
        else:
            toks = seg.get("text", "").strip().split()
            if not toks:
                continue
            dt = max(0.2, float(seg["end"]) - float(seg["start"])) / len(toks)
            for i, tok in enumerate(toks):
                nt = norm_ta(tok)
                if nt:
                    words.append({"start": float(seg["start"]) + i * dt, "end": float(seg["start"]) + (i + 1) * dt, "norm": nt})
    return words


def sim(a: str, b: str) -> float:
    return difflib.SequenceMatcher(None, a, b, autojunk=False).ratio() if a and b else 0.0


def match_phrase(q_norm: str, w_norms, lo: int, hi: int, approx_words: int):
    if not q_norm or lo >= len(w_norms):
        return None
    hi = min(len(w_norms), hi)
    qlen = len(q_norm)
    q_bi = {q_norm[i:i+2] for i in range(max(1, qlen - 1))}
    max_w = max(4, int(round(approx_words * 1.9)))
    best = None
    for i in range(lo, hi):
        hd = w_norms[i][:3]
        if not any(hd[k:k+2] in q_bi for k in range(max(1, len(hd) - 1))) and sim(w_norms[i], q_norm[:len(w_norms[i])+2]) < 0.48:
            continue
        acc = ""
        for j in range(i, min(hi, i + max_w)):
            acc += w_norms[j]
            if len(acc) < qlen * 0.55:
                continue
            sc = sim(q_norm, acc)
            if best is None or sc > best[0]:
                best = (sc, i, j)
            if len(acc) > qlen * 1.40:
                break
    return best


def tag_label_ta(tag: str, part: int, verse_num: int):
    tl = tag.lower()
    if "speech" in tl:
        return "• காப்பு •"
    if "chorus" in tl:
        return "• பல்லவி •"
    return f"• பாடல் {verse_num} •"


def build(ver: str, md_path: Path, whisper_path: Path, out_json: Path):
    stanzas = parse_stanzas_md(md_path)
    wjson = json.loads(whisper_path.read_text(encoding="utf-8"))
    words = flatten_words(wjson)
    w_norms = [w["norm"] for w in words]
    dur = float(wjson["duration"])
    print(f"[{ver}] {len(stanzas)} stanzas | {len(words)} Whisper words | dur={dur:.2f}s")

    # Pass 1: Anchor EVERY stanza start (wide forward scan for [Chorus] & new Part starts!)
    # AND detect stanza end using its last line!
    matches = [None] * len(stanzas)
    cur_wi = 0
    chorus_resets = 0
    stanza_anchors = 0

    for si, st in enumerate(stanzas):
        is_chorus = "chorus" in st["tag"].lower()
        is_part_start = (si == 0 or st["part"] != stanzas[si - 1]["part"])
        nw_head = max(2, len(st["lines"][0].split()))
        nw_tail = max(2, len(st["lines"][-1].split()))

        # Generous forward lookahead on chorus & part starts to ALWAYS reset drift!
        look = 280 if is_chorus else (240 if is_part_start else 130)
        res_h = match_phrase(st["head_norm"], w_norms, cur_wi, cur_wi + look, nw_head)

        if res_h is None or res_h[0] < (0.50 if is_chorus else 0.54):
            # Try broader chorus/part reset scan
            if is_chorus or is_part_start:
                res_h2 = match_phrase(st["head_norm"], w_norms, cur_wi, cur_wi + 480, nw_head)
                if res_h2 and (res_h is None or res_h2[0] > res_h[0] + 0.06):
                    res_h = res_h2

        if res_h and res_h[0] >= 0.46:
            hsc, hs, he = res_h
            # Now locate tail line within [he+1 .. he+90]
            tail_hi = min(len(words), he + max(25, len(st["lines"]) * 18))
            if len(st["lines"]) >= 2:
                res_t = match_phrase(st["tail_norm"], w_norms, he + 1, tail_hi, nw_tail)
            else:
                res_t = (hsc, hs, he)
            if res_t and res_t[0] >= 0.44:
                t_end_wi = res_t[2]
                t_end = words[t_end_wi]["end"]
                tsc = res_t[0]
            else:
                t_end_wi = min(len(words) - 1, he + max(8, sum(len(l.split()) for l in st["lines"][1:])))
                t_end = max(words[he]["end"] + 4.0, words[t_end_wi]["end"])
                tsc = 0.0

            matches[si] = {
                "start": words[hs]["start"],
                "end": max(words[hs]["start"] + 3.0, t_end),
                "head_score": round(hsc, 3),
                "tail_score": round(tsc, 3),
                "mode": "CHORUS_RESET" if is_chorus else ("PART_RESET" if is_part_start else "STANZA_ANCHOR"),
            }
            cur_wi = max(cur_wi + 1, t_end_wi + 1)
            if is_chorus:
                chorus_resets += 1
            stanza_anchors += 1

    # Pass 2: Interpolate ONLY unmatched stanzas between neighboring matched anchors
    # Clamping stanza durations to realistic singing windows (~14s..28s) so instrumental gaps stay BLANK!
    n = len(stanzas)
    for si in range(n):
        if matches[si] is not None:
            continue
        li = si - 1
        while li >= 0 and matches[li] is None:
            li -= 1
        ri = si + 1
        while ri < n and matches[ri] is None:
            ri += 1
        t_l = matches[li]["end"] if li >= 0 else 0.0
        t_r = matches[ri]["start"] if ri < n else dur
        gap_n = ri - li - 1
        pos = si - li
        span = max(8.0 * gap_n, t_r - t_l)
        if span > gap_n * 28.0:
            est = 20.0
            t0 = t_l + (pos - 1) * est
            t1 = min(t_r, t0 + est)
        else:
            dt = span / gap_n
            t0 = t_l + (pos - 1) * dt
            t1 = t0 + dt
        matches[si] = {
            "start": round(max(0.0, t0), 3),
            "end": round(min(dur, max(t0 + 4.0, t1)), 3),
            "head_score": 0.0,
            "tail_score": 0.0,
            "mode": "INTERP",
        }

    # Pass 3: Build clean non-overlapping stanza cards with Tamil labels
    cards = []
    verse_counter = 0
    for si, st in enumerate(stanzas):
        m = matches[si]
        t0, t1 = float(m["start"]), float(m["end"])
        if cards and t0 < cards[-1]["end"]:
            mid = (t0 + cards[-1]["end"]) / 2.0
            cards[-1]["end"] = round(max(cards[-1]["start"] + 2.0, mid), 3)
            t0 = cards[-1]["end"]
        t1 = max(t0 + 2.5, t1)
        if "verse" in st["tag"].lower():
            verse_counter += 1
        cards.append({
            "idx": si + 1,
            "part": st["part"],
            "tag": st["tag"],
            "label": tag_label_ta(st["tag"], st["part"], verse_counter),
            "start": round(t0, 3),
            "end": round(t1, 3),
            "lines": st["lines"],
            "mode": m["mode"],
            "head_score": m["head_score"],
            "tail_score": m["tail_score"],
        })

    out_json.write_text(json.dumps(cards, ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"[{ver}] DONE: {len(cards)} stanza cards | anchored={stanza_anchors}/{n} ({100*stanza_anchors/max(1,n):.1f}%) | chorus_resets={chorus_resets}", flush=True)
    assert stanza_anchors >= max(10, int(n * 0.35)), f"FATAL: too few real stanza anchors ({stanza_anchors}/{n}) — refusing to render misaligned video!"
    for c in cards[:10]:
        print(f"  #{c['idx']:3d} [{c['start']:7.2f} -> {c['end']:7.2f}] ({c['mode']:13s} h={c['head_score']:.2f} t={c['tail_score']:.2f}) {c['label']} | {c['lines'][0][:40]}")
    print("  --- Around 135..200s (Clip 2 window) ---")
    for c in cards:
        if c["end"] >= 135 and c["start"] <= 200:
            print(f"  #{c['idx']:3d} [{c['start']:7.2f} -> {c['end']:7.2f}] ({c['mode']:13s} h={c['head_score']:.2f}) {c['label']} | {c['lines'][0][:45]}")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--version", required=True)
    ap.add_argument("--md", required=True)
    ap.add_argument("--whisper", required=True)
    ap.add_argument("--out", required=True)
    args = ap.parse_args()
    build(args.version, Path(args.md), Path(args.whisper), Path(args.out))
