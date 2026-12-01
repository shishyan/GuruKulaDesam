#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
notes_client.py
Zero-dependency Python SDK for querying the 7x7x7 Google Keep Notes Repository (`nagaraj957@gmail.com`)
and Guru Kula Desam Song Lyrics Repository (`gurukuladesam@gmail.com`) from Google Drive, Colab, or local scripts.

Usage:
    from notes_client import NotesRepo

    repo = NotesRepo()
    tree = repo.hierarchy_tree()  # Full 7 x 7 x 7 {Parent: {Child: {Grandchild: count}}}
    cars = repo.by_hierarchy(parent="House & Vehicles", child="Cars")
    jazz = repo.by_hierarchy(parent="House & Vehicles", child="Cars", grandchild="Honda Jazz TN99U6016")
    hits = repo.search("Property Tax")

    lyrics = NotesRepo.guru_kula_desam_lyrics()
    palani = lyrics.by_hierarchy(parent="Murugan & Thiruppugazh", child="Thiruppugazh", grandchild="Palani Thiruppugazh")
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

    def hierarchy_tree(self) -> dict:
        """Return nested 7x7x7 `{parent: {child: {grandchild: count}}}` tree."""
        conn = self._connect()
        try:
            rows = conn.execute(
                """
                SELECT parent_category, child_category, grandchild_category, COUNT(*) as cnt
                FROM notes
                GROUP BY parent_category, child_category, grandchild_category
                ORDER BY parent_category, child_category, grandchild_category
                """
            ).fetchall()
            tree = {}
            for r in rows:
                tree.setdefault(r["parent_category"], {}).setdefault(r["child_category"], {})[r["grandchild_category"]] = r["cnt"]
            return tree
        finally:
            conn.close()

    def by_hierarchy(
        self,
        parent: Optional[str] = None,
        child: Optional[str] = None,
        grandchild: Optional[str] = None,
        include_archived: bool = True,
    ) -> list[dict]:
        """Filter notes by 1, 2, or all 3 levels of the 7x7x7 hierarchy (`parent`, `child`, `grandchild`)."""
        conn = self._connect()
        try:
            clauses, params = [], []
            if parent:
                clauses.append("parent_category = ?")
                params.append(parent)
            if child:
                clauses.append("child_category = ?")
                params.append(child)
            if grandchild:
                clauses.append("grandchild_category = ?")
                params.append(grandchild)
            if not include_archived:
                clauses.append("archived = 0")
            where_sql = ("WHERE " + " AND ".join(clauses)) if clauses else ""
            rows = conn.execute(f"SELECT * FROM notes {where_sql} ORDER BY pinned DESC, updated DESC", params).fetchall()
            return [self._row_to_dict(r) for r in rows]
        finally:
            conn.close()

    def by_label(self, label: str, include_archived: bool = True) -> list[dict]:
        return self.by_hierarchy(parent=label, include_archived=include_archived)

    def search(self, query: str, limit: int = 25, include_archived: bool = True) -> list[dict]:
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
                    WHERE (n.title LIKE ? OR n.body LIKE ? OR n.ocr_text LIKE ? OR n.hierarchy_path LIKE ?)
                    {arch_clause}
                    ORDER BY n.pinned DESC, n.updated DESC
                    LIMIT ?
                    """,
                    (pat, pat, pat, pat, limit),
                ).fetchall()
            return [self._row_to_dict(r) for r in rows]
        finally:
            conn.close()

    def all_notes(self, include_archived: bool = True) -> list[dict]:
        return self.by_hierarchy(include_archived=include_archived)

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

    ap = argparse.ArgumentParser(description="Query 7x7x7 Google Keep Notes or GuruKulaDesam Song Lyrics Repository")
    ap.add_argument("query", nargs="?", default="", help="Search query")
    ap.add_argument("--lyrics", action="store_true", help="Search GuruKulaDesam Song Lyrics repository")
    ap.add_argument("--tree", action="store_true", help="Print the complete 7x7x7 hierarchy tree")
    ap.add_argument("--parent", type=str, default="", help="Filter by Parent Category (L1)")
    ap.add_argument("--child", type=str, default="", help="Filter by Child Sub-Category (L2)")
    ap.add_argument("--grandchild", type=str, default="", help="Filter by Grandchild Section (L3)")
    ap.add_argument("--limit", type=int, default=20, help="Max results")
    args = ap.parse_args()

    repo = NotesRepo.guru_kula_desam_lyrics() if args.lyrics else NotesRepo()
    if args.tree:
        tree = repo.hierarchy_tree()
        print(f"🗂️ 7x7x7 Hierarchy Tree ({repo.root}):")
        for p, cmap in tree.items():
            p_tot = sum(sum(gm.values()) for gm in cmap.values())
            print(f"  [{p}] ({p_tot} notes, {len(cmap)}/7 children)")
            for c, gmap in cmap.items():
                c_tot = sum(gmap.values())
                print(f"    └── {c} ({c_tot} notes, {len(gmap)}/7 sections)")
                for g, cnt in gmap.items():
                    print(f"          • {g}: {cnt}")
    else:
        if args.parent or args.child or args.grandchild:
            results = repo.by_hierarchy(args.parent or None, args.child or None, args.grandchild or None)[: args.limit]
        elif args.query:
            results = repo.search(args.query, limit=args.limit)
        else:
            results = repo.all_notes()[: args.limit]
        print(f"📚 Repository: {repo.root} | Showing {len(results)} matches:")
        for i, r in enumerate(results, 1):
            print(f"{i:2d}. [{r['updated'][:10]}] {r['hierarchy_path']} :: {r['title']}")
            print(f"    -> {r['md_file']}")
