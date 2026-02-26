# Deploy Script for PROJECT_IO
# Checks environment and builds frontend

Write-Host "🚀 Starting Deployment Checks..." -ForegroundColor Cyan

# 1. Check Backend Environment
Write-Host "`n📦 Checking Backend..." -ForegroundColor Yellow
if (Test-Path "project_io\scraper\requirements.txt") {
    Write-Host "✅ requirements.txt found" -ForegroundColor Green
} else {
    Write-Host "❌ requirements.txt missing!" -ForegroundColor Red
    exit 1
}

if (Test-Path "project_io\.env") {
    Write-Host "✅ .env found" -ForegroundColor Green
} else {
    Write-Host "⚠️ .env missing! Please copy .env.example" -ForegroundColor Yellow
}

# 2. Check Frontend Build
Write-Host "`n🖥️  Checking Frontend..." -ForegroundColor Yellow
Set-Location "frontend"

if (Test-Path "package.json") {
    Write-Host "✅ package.json found" -ForegroundColor Green
    
    Write-Host "🔨 Running Build..." -ForegroundColor Cyan
    npm install
    npm run build
    
    if ($LASTEXITCODE -eq 0) {
        Write-Host "✅ Frontend Build Success!" -ForegroundColor Green
    } else {
        Write-Host "❌ Frontend Build Failed!" -ForegroundColor Red
        exit 1
    }
} else {
    Write-Host "❌ frontend/package.json missing!" -ForegroundColor Red
    exit 1
}

Set-Location ..

Write-Host "`n✨ Deployment Checks Completed! System is ready for production." -ForegroundColor Green
