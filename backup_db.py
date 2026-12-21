"""Database backup utility for PMML SQLite database."""
import os
import shutil
from datetime import datetime


def backup_database(db_path: str = "pmml.db", backup_dir: str = "backups") -> str:
    os.makedirs(backup_dir, exist_ok=True)
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    dest = os.path.join(backup_dir, f"pmml_backup_{timestamp}.db")
    shutil.copy2(db_path, dest)
    return dest


if __name__ == "__main__":
    path = backup_database()
    print(f"Database backed up to: {path}")
