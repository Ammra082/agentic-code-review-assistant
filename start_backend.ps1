#!/usr/bin/env pwsh
# Start the backend development server
# Usage: .\start_backend.ps1

$ErrorActionPreference = "Stop"

Write-Host "🚀 Starting Agentic Code Review Backend..." -ForegroundColor Cyan
Write-Host ""

# Ensure we're in the right directory
$scriptDir = Split-Path -Parent $MyInvocation.MyCommand.Path
Set-Location $scriptDir

# Create workspace directories
New-Item -ItemType Directory -Force -Path "workspace\temp_repos" | Out-Null
New-Item -ItemType Directory -Force -Path "workspace\jobs" | Out-Null
New-Item -ItemType Directory -Force -Path "data" | Out-Null

# Verify .env exists
if (-not (Test-Path ".env")) {
    Write-Host "⚠️  .env file not found. Copying from .env.example..." -ForegroundColor Yellow
    Copy-Item ".env.example" ".env"
    Write-Host "   Please edit .env and add your credentials, then re-run." -ForegroundColor Yellow
    exit 1
}

# Set PYTHONPATH
$env:PYTHONPATH = ".\backend"

Write-Host "📡 Backend API:  http://localhost:8000" -ForegroundColor Green
Write-Host "📚 API Docs:     http://localhost:8000/docs" -ForegroundColor Green
Write-Host ""

python -m uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload --app-dir backend
