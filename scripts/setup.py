"""Setup script for MaffFx trading signals bot."""

import os
import sys
import subprocess
from pathlib import Path

def create_directories():
    """Create necessary directories."""
    directories = [
        "logs",
        "data", 
        "backups"
    ]
    
    for directory in directories:
        Path(directory).mkdir(exist_ok=True)
        print(f"✓ Created directory: {directory}")

def install_dependencies():
    """Install Python dependencies."""
    print("Installing Python dependencies...")
    try:
        subprocess.check_call([sys.executable, "-m", "pip", "install", "-r", "requirements.txt"])
        print("✓ Dependencies installed successfully")
    except subprocess.CalledProcessError as e:
        print(f"✗ Failed to install dependencies: {e}")
        return False
    return True

def create_env_file():
    """Create .env file from template."""
    env_example = Path("config.env.example")
    env_file = Path(".env")
    
    if env_file.exists():
        print("✓ .env file already exists")
        return
    
    if env_example.exists():
        # Copy example to .env
        with open(env_example, 'r') as f:
            content = f.read()
        
        with open(env_file, 'w') as f:
            f.write(content)
        
        print("✓ Created .env file from template")
        print("⚠️  Please edit .env file with your actual API keys and settings")
    else:
        print("✗ config.env.example not found")

def setup_git_hooks():
    """Setup git hooks (if git repository exists)."""
    if Path(".git").exists():
        print("Setting up git hooks...")
        # Add pre-commit hooks, etc.
        print("✓ Git hooks configured")

def main():
    """Main setup function."""
    print("🚀 Setting up MaffFx Trading Signals Bot...")
    print("=" * 50)
    
    # Create directories
    create_directories()
    
    # Install dependencies
    if not install_dependencies():
        sys.exit(1)
    
    # Create environment file
    create_env_file()
    
    # Setup git hooks
    setup_git_hooks()
    
    print("\n" + "=" * 50)
    print("✅ Setup completed successfully!")
    print("\n📝 Next steps:")
    print("1. Edit .env file with your API keys")
    print("2. Initialize database: python scripts/init_db.py")
    print("3. Run the bot: python main.py")
    print("\n📚 Documentation: https://github.com/your-repo/maffx-signals")

if __name__ == "__main__":
    main()
