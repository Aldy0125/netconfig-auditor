"""CI-only API with temporary backup fixtures. No router, credentials or real backup files."""
from pathlib import Path
import sys
import tempfile

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

import uvicorn
from backend.app.main import app
from scripts.config_audit.backup import BackupRepository, DEFAULT_CONFIG_FILES


def main():
    with tempfile.TemporaryDirectory(prefix="nca-ci-backup-") as directory:
        root = Path(directory)
        source = root / "source"
        source.mkdir()
        for name in DEFAULT_CONFIG_FILES:
            (source / name).write_text("CI fixture only\n", encoding="utf-8")
        app.state.backups_root = root / "backups"
        repository = BackupRepository(app.state.backups_root)
        repository.create_backup(source_dir=source, device="R1", backup_id="CI-VERIFIED")
        bad = repository.create_backup(source_dir=source, device="R2", backup_id="CI-FAILED")
        (Path(bad.backup_path) / "config" / "frr.conf").write_text("CI tampered fixture\n", encoding="utf-8")
        uvicorn.run(app, host="127.0.0.1", port=8000)


if __name__ == "__main__":
    main()
