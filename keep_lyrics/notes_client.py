#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
notes_client.py
Zero-dependency Python SDK for querying the Google Keep Notes Repository (`nagaraj957@gmail.com`)
and Guru Kula Desam Song Lyrics Repository (`gurukuladesam@gmail.com`) from:
  1. Local Linux / Windows Google Drive mounts (`/home/shishyan/GoogleDrive_GuruKulaDesam/...`)
  2. Google Colab Drive mounts (`/content/drive/MyDrive/...`)
  3. Local GitHub clones (`/home/shishyan/GitHub/Notes-Repository` & `/home/shishyan/GitHub/GuruKulaDesam/keep_lyrics`)
  4. On-demand `rclone copy` fallback (`gdrive:Notes_Repository`) when running on headless cloud VMs without FUSE mount!

Usage in any Google Drive / Colab / Automation script:
    from notes_client import NotesRepo

    repo = NotesRepo()                         # nagaraj957@gmail.com general notes (420 notes)
    matches = repo.search("property tax")      # instant SQLite FTS5 search (Tamil + English + labels + tags + OCR)
    house = repo.by_label("House")             # filter by Google Keep label
    banking = repo.by_tag("banking-finance")   # filter by fine-grained #tag

    lyrics = NotesRepo.guru_kula_desam_lyrics() # gurukuladesam@gmail.com song lyrics & mantras (269 notes)
    songs = lyrics.by_label("Murugan & Thiruppugazh")
"""
import json
import os
import sqlite3
import subprocess
import tempfile
from pathlib import Path
from typing import Optional


DEFAULT_NOTES_CANDIDATES = [
    Path(__file__).resolve().parent,
    Path("/home/shishyan/GoogleDrive_GuruKulaDesam/Notes_Repository"),
    Path("/home/shishyan/GitHub/Notes-Repository"),
    Path("/home/shishyan/GitHub/Shishyan/Notes-Repository"),
    Path("/content/drive/MyDrive/Notes_Repository"),
    Path("/content/drive/My Drive/Notes_Repository"),
]

DEFAULT_LYRICS_CANDIDATES = [
    Path("/home/shishyan/GoogleDrive_GuruKulaDesam/GuruKulaDesam/Keep_Song_Lyrics"),
    Path("/home/shishyan/GitHub/GuruKulaDesam/keep_lyrics"),
    Path("/home/shishyan/GitHub/Shishyan/GuruKulaDesam/keep_lyrics"),
    Path("/content/drive/MyDrive/GuruKulaDesam/Keep_Song_Lyrics"),
    Path("/content/drive/My Drive/GuruKulaDesam/Keep_Song_Lyrics"),
]


class NotesRepo:
    def __init__(
        self,
        root_dir: Optional[str | Path] = None,
        db_prefix: str = "MASTER_NOTES",
        rclone_remote_dir: str = "gdrive:Notes_Repository",
    ):
        self.db_prefix = db_prefix
        self.rclone_remote_dir = rclone_remote_dir
        self.root = self._resolve_root(root_dir, db_prefix, rclone_remote_dir)
        self.sqlite_path = self.root / f"{db_prefix}.sqlite"
        self.jsonl_path = self.root / f"{db_prefix}.jsonl"

    @classmethod
    def guru_kula_desam_lyrics(cls, root_dir: Optional[str | Path] = None) -> "NotesRepo":
        """Open the Guru Kula Desam Sacred Song Lyrics & Mantras Keep repository (`gurukuladesam@gmail.com`)."""
        if root_dir is None:
            for cand in DEFAULT_LYRICS_CANDIDATES:
                if (cand / "MASTER_LYRICS.sqlite").exists():
                    root_dir = cand
                    break
        return cls(
            root_dir=root_dir,
            db_prefix="MASTER_LYRICS",
            rclone_remote_dir="gdrive:GuruKulaDesam/Keep_Song_Lyrics",
        )

    @staticmethod
    def _resolve_root(root_dir: Optional[str | Path], db_prefix: str, rclone_remote: str) -> Path:
        if root_dir is not None:
            p = Path(root_dir).expanduser().resolve()
            if (p / f"{db_prefix}.sqlite").exists():
                return p

        env_override = os.environ.get("KEEP_NOTES_REPO_DIR")
        if env_override:
            p = Path(env_override).expanduser().resolve()
            if (p / f"{db_prefix}.sqlite").exists():
                return p

        candidates = DEFAULT_LYRICS_CANDIDATES if db_prefix == "MASTER_LYRICS" else DEFAULT_NOTES_CANDIDATES
        for cand in candidates:
            if (cand / f"{db_prefix}.sqlite").exists():
                return cand

        cache_dir = Path(tempfile.gettempdir()) / f"keep_repo_cache_{db_prefix.lower()}"
        cache_dir.mkdir(parents=True, exist_ok=True)
        for fname in (f"{db_prefix}.sqlite", f"{db_prefix}.jsonl", "NOTES_INDEX.json"):
            subprocess.run(
                ["rclone", "copy", f"{rclone_remote}/{fname}", str(cache_dir)],
                check=False,
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
            )
        if (cache_dir / f"{db_prefix}.sqlite").exists():
            return cache_dir

        raise FileNotFoundError(
            f"Could not locate {db_prefix}.sqlite in local/Colab Google Drive mounts, GitHub clones, or {rclone_remote}."
        )

    def _connect(self) -> sqlite3.Connection:
        db_target = self.sqlite_path
        if "/GoogleDrive" in str(db_target) or "/drive/" in str(db_target):
            tmp_db = Path(tempfile.gettempdir()) / f"_cached_{self.db_prefix}_{db_target.stat().st_mtime_ns}.sqlite"
            if not tmp_db.exists():
                tmp_db.write_bytes(db_target.read_bytes())
            db_target = tmp_db
        conn = sqlite3.connect(str(db_target))
        conn.row_factory = sqlite3.Row
        return conn

    @staticmethod
    def _row_to_dict(row: sqlite3.Row) -> dict:
        d = dict(row)
        for k, out_k in (
            ("labels_json", "labels"),
            ("tags_json", "tags"),
            ("checklist_json", "checklist"),
            ("attachments_json", "attachments"),
        ):
            if k in d:
                d[out_k] = json.loads(d.pop(k) or "[]")
        d["pinned"] = bool(d.get("pinned"))
        d["archived"] = bool(d.get("archived"))
        return d

    def search(self, query: str, limit: int = 25, include_archived: bool = True) -> list[dict]:
        """Full-text search (FTS5 with automatic LIKE fallback for substring/Tamil partial queries)."""
        conn = self._connect()
        try:
            arch_clause = "" if include_archived else "AND n.archived = 0"
            try:
                rows = conn.execute(
                    f"""
                    SELECT n.*
                    FROM notes_fts f
                    JOIN notes n ON n.id = f.id
                    WHERE notes_fts MATCH ? {arch_clause}
                    ORDER BY rank
                    LIMIT ?
                    """,
                    (query, limit),
                ).fetchall()
            except sqlite3.OperationalError:
                rows = []

            if not rows:
                pat = f"%{query}%"
                rows = conn.execute(
                    f"""
                    SELECT n.*
                    FROM notes n
                    WHERE (n.title LIKE ? OR n.body LIKE ? OR n.ocr_text LIKE ? OR n.labels_json LIKE ? OR n.tags_json LIKE ?)
                    {arch_clause}
                    ORDER BY n.pinned DESC, n.updated DESC
                    LIMIT ?
                    """,
                    (pat, pat, pat, pat, pat, limit),
                ).fetchall()
            return [self._row_to_dict(r) for r in rows]
        finally:
            conn.close()

    def by_label(self, label: str, include_archived: bool = True) -> list[dict]:
        conn = self._connect()
        try:
            arch_clause = "" if include_archived else "AND archived = 0"
            rows = conn.execute(
                f"SELECT * FROM notes WHERE labels_json LIKE ? {arch_clause} ORDER BY pinned DESC, updated DESC",
                (f'%"{label}"%',),
            ).fetchall()
            return [self._row_to_dict(r) for r in rows]
        finally:
            conn.close()

    def by_tag(self, tag: str, include_archived: bool = True) -> list[dict]:
        tag_clean = tag.lstrip("#")
        conn = self._connect()
        try:
            arch_clause = "" if include_archived else "AND archived = 0"
            rows = conn.execute(
                f"SELECT * FROM notes WHERE tags_json LIKE ? {arch_clause} ORDER BY pinned DESC, updated DESC",
                (f'%"{tag_clean}"%',),
            ).fetchall()
            return [self._row_to_dict(r) for r in rows]
        finally:
            conn.close()

    def all_notes(self, include_archived: bool = True) -> list[dict]:
        conn = self._connect()
        try:
            arch_clause = "" if include_archived else "WHERE archived = 0"
            rows = conn.execute(f"SELECT * FROM notes {arch_clause} ORDER BY pinned DESC, updated DESC").fetchall()
            return [self._row_to_dict(r) for r in rows]
        finally:
            conn.close()

    def get(self, note_id_or_title: str) -> Optional[dict]:
        conn = self._connect()
        try:
            row = conn.execute(
                "SELECT * FROM notes WHERE id = ? OR server_id = ? OR title = ? LIMIT 1",
                (note_id_or_title, note_id_or_title, note_id_or_title),
            ).fetchone()
            return self._row_to_dict(row) if row else None
        finally:
            conn.close()


if __name__ == "__main__":
    import argparse

    ap = argparse.ArgumentParser(description="Query Google Keep Notes or GuruKulaDesam Song Lyrics Repository")
    ap.add_argument("query", nargs="?", default="", help="Search query (leave empty to list summary)")
    ap.add_argument("--lyrics", action="store_true", help="Search GuruKulaDesam Song Lyrics repository")
    ap.add_argument("--label", type=str, default="", help="Filter by Keep label")
    ap.add_argument("--tag", type=str, default="", help="Filter by fine-grained #tag")
    ap.add_argument("--limit", type=int, default=20, help="Max results")
    args = ap.parse_args()

    repo = NotesRepo.guru_kula_desam_lyrics() if args.lyrics else NotesRepo()
    if args.label:
        results = repo.by_label(args.label)[: args.limit]
    elif args.tag:
        results = repo.by_tag(args.tag)[: args.limit]
    elif args.query:
        results = repo.search(args.query, limit=args.limit)
    else:
        results = repo.all_notes()[: args.limit]

    print(f"📚 Repository: {repo.root} | Showing {len(results)} matches:")
    for i, r in enumerate(results, 1):
        snip = " ".join((r["body"] or r["ocr_text"]).split())[:120]
        print(f"{i:2d}. [{r['updated'][:10]} | {r['status']}] {r['title']} | labels={r['labels']} | tags={r.get('tags', [])}")
        if snip:
            print(f"    {snip}")
        print(f"    -> {r['md_file']}")
