"""Simple run script for development."""

import subprocess
import sys
import os
from pathlib import Path

def main():
    """Run the MaffFx bot."""
    # Change to project directory
    project_root = Path(__file__).parent.parent
    os.chdir(project_root)
    
    print("🚀 Starting MaffFx Trading Signals Bot...")
    print(f"📁 Working directory: {project_root}")
    
    # Check if .env exists
    if not Path(".env").exists():
        print("❌ .env file not found!")
        print("📝 Please copy config.env.example to .env and configure your settings")
        return 1
    
    # Run the main application
    try:
        subprocess.run([sys.executable, "main.py"], check=True)
    except KeyboardInterrupt:
        print("\n👋 Bot stopped by user")
        return 0
    except subprocess.CalledProcessError as e:
        print(f"❌ Bot failed with exit code {e.returncode}")
        return e.returncode
    except Exception as e:
        print(f"❌ Unexpected error: {e}")
        return 1

if __name__ == "__main__":
    sys.exit(main())
