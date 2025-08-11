"""Database backup utility."""

import os
import sys
import subprocess
from datetime import datetime
from pathlib import Path

# Add project root to path
project_root = Path(__file__).parent.parent
sys.path.insert(0, str(project_root))

from config.settings import settings

def create_backup():
    """Create a database backup."""
    try:
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        backup_dir = Path("backups")
        backup_dir.mkdir(exist_ok=True)
        
        if settings.database_url.startswith("postgresql://"):
            # PostgreSQL backup
            backup_file = backup_dir / f"maffx_backup_{timestamp}.sql"
            
            # Extract connection details
            db_url = settings.database_url
            # Format: postgresql://user:pass@host:port/dbname
            
            cmd = [
                "pg_dump",
                db_url,
                "-f", str(backup_file),
                "--verbose"
            ]
            
            print(f"Creating PostgreSQL backup: {backup_file}")
            subprocess.run(cmd, check=True)
            
        elif settings.database_url.startswith("sqlite://"):
            # SQLite backup
            db_file = settings.database_url.replace("sqlite:///", "")
            backup_file = backup_dir / f"maffx_backup_{timestamp}.db"
            
            print(f"Creating SQLite backup: {backup_file}")
            
            # Simple file copy for SQLite
            import shutil
            shutil.copy2(db_file, backup_file)
            
        else:
            print("❌ Unsupported database type for backup")
            return False
        
        print(f"✅ Backup created successfully: {backup_file}")
        
        # Cleanup old backups (keep last 7 days)
        cleanup_old_backups(backup_dir)
        
        return True
        
    except Exception as e:
        print(f"❌ Backup failed: {e}")
        return False

def cleanup_old_backups(backup_dir: Path, keep_days: int = 7):
    """Remove old backup files."""
    try:
        cutoff_time = datetime.now().timestamp() - (keep_days * 24 * 3600)
        
        for backup_file in backup_dir.glob("maffx_backup_*"):
            if backup_file.stat().st_mtime < cutoff_time:
                backup_file.unlink()
                print(f"🗑️  Removed old backup: {backup_file.name}")
        
    except Exception as e:
        print(f"⚠️  Error cleaning up old backups: {e}")

def restore_backup(backup_file: str):
    """Restore from a backup file."""
    try:
        backup_path = Path(backup_file)
        if not backup_path.exists():
            print(f"❌ Backup file not found: {backup_file}")
            return False
        
        if settings.database_url.startswith("postgresql://"):
            # PostgreSQL restore
            cmd = [
                "psql",
                settings.database_url,
                "-f", str(backup_path),
                "--verbose"
            ]
            
            print(f"Restoring PostgreSQL backup: {backup_path}")
            subprocess.run(cmd, check=True)
            
        elif settings.database_url.startswith("sqlite://"):
            # SQLite restore
            db_file = settings.database_url.replace("sqlite:///", "")
            
            print(f"Restoring SQLite backup: {backup_path}")
            import shutil
            shutil.copy2(backup_path, db_file)
            
        print("✅ Backup restored successfully")
        return True
        
    except Exception as e:
        print(f"❌ Restore failed: {e}")
        return False

def main():
    """Main backup utility function."""
    if len(sys.argv) < 2:
        print("📋 MaffFx Database Backup Utility")
        print("Usage:")
        print("  python scripts/backup_db.py backup")
        print("  python scripts/backup_db.py restore <backup_file>")
        return 1
    
    command = sys.argv[1]
    
    if command == "backup":
        success = create_backup()
        return 0 if success else 1
        
    elif command == "restore":
        if len(sys.argv) < 3:
            print("❌ Please specify backup file to restore")
            return 1
        
        backup_file = sys.argv[2]
        success = restore_backup(backup_file)
        return 0 if success else 1
        
    else:
        print(f"❌ Unknown command: {command}")
        return 1

if __name__ == "__main__":
    sys.exit(main())
