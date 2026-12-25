"""Where corpus tables live: a pinned Hugging Face revision, or local files in tests."""

import json
import os
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Protocol

import httpx

HUB = "https://huggingface.co"


@dataclass(frozen=True)
class SourceFile:
    table: str
    path: str
    url: str
    size: int
    sha256: str | None


class CorpusSource(Protocol):
    repo: str
    revision: str

    def files(self) -> list[SourceFile]: ...


def table_urls(source: CorpusSource, table: str) -> list[str]:
    urls = [f.url for f in source.files() if f.table == table]
    if not urls:
        raise LookupError(f"Tabella '{table}' assente in {source.repo}@{source.revision}")
    return urls


class HubSource:
    """File manifest of one dataset repository at an immutable commit, cached on disk."""

    def __init__(self, repo: str, revision: str, manifest_dir: Path, token: str | None = None):
        self.repo = repo
        self.revision = revision
        self._manifest_path = manifest_dir / f"{repo.replace('/', '__')}@{revision}.json"
        self._token = token
        self._files: list[SourceFile] | None = None

    def files(self) -> list[SourceFile]:
        if self._files is None:
            self._files = self._read_manifest() or self._fetch_manifest()
        return self._files

    def _read_manifest(self) -> list[SourceFile] | None:
        if not self._manifest_path.is_file():
            return None
        data = json.loads(self._manifest_path.read_text(encoding="utf-8"))
        return [SourceFile(**item) for item in data["files"]]

    def _fetch_manifest(self) -> list[SourceFile]:
        headers = {"Authorization": f"Bearer {self._token}"} if self._token else {}
        url: str | None = f"{HUB}/api/datasets/{self.repo}/tree/{self.revision}/data?recursive=true"
        entries: list[dict] = []
        with httpx.Client(headers=headers, timeout=60, follow_redirects=True) as client:
            while url:
                response = client.get(url)
                response.raise_for_status()
                entries.extend(response.json())
                url = response.links.get("next", {}).get("url")

        files = sorted(
            (
                SourceFile(
                    table=entry["path"].split("/")[1],
                    path=entry["path"],
                    url=f"{HUB}/datasets/{self.repo}/resolve/{self.revision}/{entry['path']}",
                    size=entry["size"],
                    sha256=(entry.get("lfs") or {}).get("oid"),
                )
                for entry in entries
                if entry["type"] == "file" and entry["path"].endswith(".parquet")
            ),
            key=lambda f: f.path,
        )
        if not files:
            raise LookupError(f"Nessun file Parquet in {self.repo}@{self.revision}")
        self._write_manifest(files)
        return files

    def _write_manifest(self, files: list[SourceFile]) -> None:
        payload = {"repo": self.repo, "revision": self.revision, "files": [asdict(f) for f in files]}
        self._manifest_path.parent.mkdir(parents=True, exist_ok=True)
        temporary = self._manifest_path.with_suffix(".tmp")
        temporary.write_text(json.dumps(payload, indent=2), encoding="utf-8")
        os.replace(temporary, self._manifest_path)


class LocalSource:
    def __init__(self, tables: dict[str, list[Path]], repo: str = "local", revision: str = "local"):
        self.repo = repo
        self.revision = revision
        self._files = [
            SourceFile(table, path.name, path.as_posix(), path.stat().st_size, None)
            for table, paths in tables.items()
            for path in paths
        ]

    def files(self) -> list[SourceFile]:
        return self._files
