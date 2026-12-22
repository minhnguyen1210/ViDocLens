"""ADR-P6-005 release manifest, backup and restore drill on a synthetic tree (no models)."""

import json
import sqlite3
import tarfile

import pytest

from vidoclens.serving import release

IDENTITY = {"student_bundle_sha256": "a" * 64, "fixture_only": True}
GIT = {"commit": "c" * 40, "dirty_paths": []}


def tree(tmp_path):
    root = tmp_path / "repo"
    for rel in release.RELEASE_FILES:
        (root / rel).parent.mkdir(parents=True, exist_ok=True)
        (root / rel).write_text(f"content of {rel}\n", encoding="utf-8")
    (root / "SOURCE_OF_TRUTH.md").write_text("sot\n", encoding="utf-8")
    (root / "artifacts/phase4/x").mkdir(parents=True)
    (root / "artifacts/phase4/x/manifest.json").write_text("{}\n", encoding="utf-8")
    (root / ".env").write_text("VIDOCLENS_ACCESS_CODE_SHA256=deadbeef\n", encoding="utf-8")
    (root / "configs/.env").write_text("never\n", encoding="utf-8")
    ledger = root / "cache/teacher/phase2.sqlite"
    ledger.parent.mkdir(parents=True)
    with sqlite3.connect(ledger) as db:
        db.execute("create table spend(usd real)")
        db.execute("insert into spend values (6.08)")
    return root


def write_release(root, tmp_path):
    value = release.build_release(root, identity=IDENTITY, git=GIT, image_id="sha256:" + "d" * 64)
    path = tmp_path / "release.json"
    path.write_text(json.dumps(value), encoding="utf-8")
    return value, path


def test_release_is_content_addressed_and_verify_detects_changes(tmp_path):
    root = tree(tmp_path)
    value, _ = write_release(root, tmp_path)
    assert value["protocol"] == "vidoclens_release_v1" and len(value["release_id"]) == 16
    assert set(value["files"]) == set(release.RELEASE_FILES)
    assert release.verify_release(root, value) == []
    (root / "infra/docker/Caddyfile").write_text("changed\n", encoding="utf-8")
    assert release.verify_release(root, value) == ["infra/docker/Caddyfile"]
    tampered = dict(value, image_id="sha256:" + "e" * 64)
    assert "release_id" in release.verify_release(root, tampered)


def test_dirty_paths_keep_first_character_of_unstaged_first_line():
    # Porcelain v1 starts with a space for unstaged edits; stripping it cut "CHANGELOG.md".
    text = " M CHANGELOG.md\nM  docs/STATUS.md\n?? docs/new file.md\n"
    assert release.dirty_paths(text) == ["CHANGELOG.md", "docs/STATUS.md", "docs/new file.md"]
    assert release.dirty_paths("") == []


def test_release_refuses_missing_inputs(tmp_path):
    root = tree(tmp_path)
    (root / release.RELEASE_FILES[0]).unlink()
    with pytest.raises(FileNotFoundError):
        release.build_release(root, identity=IDENTITY, git=GIT)


def test_backup_restore_drill_round_trips_and_excludes_env(tmp_path):
    root = tree(tmp_path)
    value, path = write_release(root, tmp_path)
    archive = release.backup(root, path, tmp_path / "backups")
    with tarfile.open(archive) as tar:
        names = set(tar.getnames())
    assert "BACKUP_MANIFEST.json" in names and "release.json" in names
    assert "cache/teacher/phase2.sqlite" in names and "artifacts/phase4/x/manifest.json" in names
    assert ".env" not in names and "configs/.env" not in names
    report = release.restore_check(archive, compare_root=root)
    assert report["ok"] and report["changed_since_backup"] == []
    (root / "SOURCE_OF_TRUTH.md").write_text("edited\n", encoding="utf-8")
    assert release.restore_check(archive, compare_root=root)["changed_since_backup"] == [
        "SOURCE_OF_TRUTH.md"
    ]
    with pytest.raises(FileExistsError):
        release.backup(root, path, tmp_path / "backups")


def test_restore_check_detects_corrupt_archive(tmp_path):
    root = tree(tmp_path)
    _, path = write_release(root, tmp_path)
    archive = release.backup(root, path, tmp_path / "backups")
    data = bytearray(archive.read_bytes())
    data[len(data) // 2] ^= 0xFF
    archive.write_bytes(bytes(data))
    corrupt = release.restore_check(archive)
    assert corrupt["ok"] is False and corrupt["archive_checksum_ok"] is False
    archive.unlink()
    archive2 = release.backup(root, path, tmp_path / "backups")
    (archive2.with_name(archive2.name + ".sha256")).write_text("0" * 64 + "  x\n", encoding="utf-8")
    assert release.restore_check(archive2)["ok"] is False
