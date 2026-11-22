"""Manifest-Verwaltung: Trackt Download-Status und Versionen."""
import hashlib
import json
import os
from datetime import datetime
from typing import Optional


def _sha256_file(path: str) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


class Manifest:
    """Verwaltet manifest.json fuer Download-Tracking."""
    
    def __init__(self, manifest_path: str):
        self.path = manifest_path
        self.data = self._load()
    
    def _load(self) -> dict:
        if os.path.exists(self.path):
            with open(self.path, "r", encoding="utf-8") as f:
                return json.load(f)
        return {"sources": {}, "last_update": None}
    
    def save(self):
        os.makedirs(os.path.dirname(self.path), exist_ok=True)
        with open(self.path, "w", encoding="utf-8") as f:
            json.dump(self.data, f, indent=2, ensure_ascii=False)
    
    def is_downloaded(self, source_name: str) -> bool:
        return source_name in self.data["sources"]
    
    def get_source_info(self, source_name: str) -> Optional[dict]:
        return self.data["sources"].get(source_name)
    
    def mark_downloaded(self, source_name: str, url: str, 
                       sha256: str, size: int, record_count: int = 0):
        self.data["sources"][source_name] = {
            "url": url,
            "sha256": sha256,
            "size": size,
            "record_count": record_count,
            "downloaded_at": datetime.now().isoformat(),
        }
        self.data["last_update"] = datetime.now().isoformat()
        self.save()
    
    def mark_imported(self, source_name: str, record_count: int,
                      parser_version: Optional[str] = None):
        if source_name in self.data["sources"]:
            self.data["sources"][source_name]["imported"] = True
            self.data["sources"][source_name]["record_count"] = record_count
            self.data["sources"][source_name]["imported_at"] = datetime.now().isoformat()
            if parser_version:
                self.data["sources"][source_name]["parser_version"] = parser_version
            self.save()
    
    def get_all_sources(self) -> dict:
        return self.data["sources"]
    
    def verify_cache(self, source_name: str, cache_path: Optional[str]) -> dict:
        """Prueft eine Cache-Datei gegen den Manifesteintrag (INV-005/F05).

        status: ok | not_in_manifest | missing_cache | size_mismatch | sha256_mismatch.
        Liest nur (Hash), schreibt nie. 'ok' bindet die DATEI an den Eintrag; es belegt
        nicht, aus welchem Stand eine Datenbank gebaut wurde und ersetzt keinen
        historischen Release-/Lizenzbeleg. Das Flag imported=true ist kein Identitaetsbeweis.
        """
        info = self.get_source_info(source_name)
        if not info:
            return {"status": "not_in_manifest"}
        if not cache_path or not os.path.isfile(cache_path):
            return {"status": "missing_cache"}
        size = os.path.getsize(cache_path)
        if info.get("size") is not None and size != info["size"]:
            return {"status": "size_mismatch", "expected": info["size"], "actual": size}
        digest = _sha256_file(cache_path)
        if info.get("sha256") and digest != info["sha256"]:
            return {"status": "sha256_mismatch", "expected": info["sha256"], "actual": digest}
        return {"status": "ok", "sha256": digest, "size": size}

    def bind_db_snapshot(self, db_path: str) -> dict:
        """Bindet den aktuellen Hash/die Groesse der DB-Datei ans Manifest (explizit aufzurufen).

        Wird nirgends automatisch ausgefuehrt; die Bindung der echten Datenbank gehoert in einen
        separat freigegebenen Provenienzlauf (INV-005).
        """
        snap = {
            "sha256": _sha256_file(db_path),
            "size": os.path.getsize(db_path),
            "bound_at": datetime.now().isoformat(),
        }
        self.data["db_snapshot"] = snap
        self.save()
        return snap

    def verify_db_snapshot(self, db_path: str) -> dict:
        """status: unbound | missing_db | ok | foreign_or_changed_db."""
        snap = self.data.get("db_snapshot")
        if not snap:
            return {"status": "unbound"}
        if not os.path.isfile(db_path):
            return {"status": "missing_db"}
        digest = _sha256_file(db_path)
        if digest != snap.get("sha256"):
            return {"status": "foreign_or_changed_db", "expected": snap.get("sha256"), "actual": digest}
        return {"status": "ok", "sha256": digest}

    def needs_update(self, source_name: str, max_age_days: int = 30) -> bool:
        info = self.get_source_info(source_name)
        if not info:
            return True
        downloaded = datetime.fromisoformat(info["downloaded_at"])
        age = (datetime.now() - downloaded).days
        return age > max_age_days
