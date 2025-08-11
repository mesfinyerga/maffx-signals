# MaffFx Trading Signals Bot - Windows Startup Script

param(
    [string]$Action = "run",
    [switch]$Dev = $false
)

Write-Host "🚀 MaffFx Trading Signals Bot" -ForegroundColor Green
Write-Host "================================" -ForegroundColor Green

function Install-Dependencies {
    Write-Host "📦 Installing dependencies..." -ForegroundColor Yellow
    
    if ($Dev) {
        pip install -r requirements-dev.txt
    } else {
        pip install -r requirements.txt
    }
    
    if ($LASTEXITCODE -eq 0) {
        Write-Host "✅ Dependencies installed successfully" -ForegroundColor Green
    } else {
        Write-Host "❌ Failed to install dependencies" -ForegroundColor Red
        exit 1
    }
}

function Initialize-Database {
    Write-Host "🗄️ Initializing database..." -ForegroundColor Yellow
    
    python scripts/init_db.py
    
    if ($LASTEXITCODE -eq 0) {
        Write-Host "✅ Database initialized successfully" -ForegroundColor Green
    } else {
        Write-Host "❌ Failed to initialize database" -ForegroundColor Red
        exit 1
    }
}

function Test-Configuration {
    Write-Host "🔧 Checking configuration..." -ForegroundColor Yellow
    
    if (-not (Test-Path ".env")) {
        Write-Host "⚠️ .env file not found, creating from template..." -ForegroundColor Yellow
        Copy-Item "config.env.example" ".env"
        Write-Host "📝 Please edit .env file with your API keys and settings" -ForegroundColor Cyan
        return $false
    }
    
    Write-Host "✅ Configuration file found" -ForegroundColor Green
    return $true
}

function Start-Bot {
    Write-Host "🤖 Starting MaffFx bot..." -ForegroundColor Yellow
    
    if ($Dev) {
        python scripts/run.py
    } else {
        python main.py
    }
}

function Run-Tests {
    Write-Host "🧪 Running tests..." -ForegroundColor Yellow
    
    if (Test-Path "tests") {
        pytest tests/ -v
    } else {
        Write-Host "⚠️ No tests directory found" -ForegroundColor Yellow
    }
}

function Create-Backup {
    Write-Host "💾 Creating database backup..." -ForegroundColor Yellow
    python scripts/backup_db.py backup
}

function Show-Help {
    Write-Host "📋 Available commands:" -ForegroundColor Cyan
    Write-Host "  .\start.ps1 run         - Start the bot" -ForegroundColor White
    Write-Host "  .\start.ps1 install     - Install dependencies" -ForegroundColor White
    Write-Host "  .\start.ps1 setup       - Complete setup process" -ForegroundColor White
    Write-Host "  .\start.ps1 init-db     - Initialize database" -ForegroundColor White
    Write-Host "  .\start.ps1 test        - Run tests" -ForegroundColor White
    Write-Host "  .\start.ps1 backup      - Create database backup" -ForegroundColor White
    Write-Host ""
    Write-Host "  Add -Dev flag for development mode" -ForegroundColor Gray
    Write-Host ""
    Write-Host "📖 See docs/SETUP.md for detailed setup instructions" -ForegroundColor Cyan
}

# Main execution
switch ($Action.ToLower()) {
    "run" {
        if (Test-Configuration) {
            Start-Bot
        } else {
            Write-Host "❌ Configuration incomplete. Please edit .env file first." -ForegroundColor Red
            exit 1
        }
    }
    "install" {
        Install-Dependencies
    }
    "setup" {
        Write-Host "🔧 Running complete setup..." -ForegroundColor Yellow
        Install-Dependencies
        Test-Configuration
        Initialize-Database
        Write-Host "✅ Setup completed! Edit .env file and run: .\start.ps1 run" -ForegroundColor Green
    }
    "init-db" {
        Initialize-Database
    }
    "test" {
        Run-Tests
    }
    "backup" {
        Create-Backup
    }
    "help" {
        Show-Help
    }
    default {
        Write-Host "❌ Unknown action: $Action" -ForegroundColor Red
        Show-Help
        exit 1
    }
}