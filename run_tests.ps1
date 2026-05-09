# ═══════════════════════════════════════════════════════════════════════
# WISING TAX ENGINE — run_tests.ps1
# Single-command test runner for all 3 tiers
#
# Usage:
#   .\run_tests.ps1              # Run all tiers
#   .\run_tests.ps1 -Tier 1      # Unit tests only (no Docker needed)
#   .\run_tests.ps1 -Tier 2      # API integration (requires Docker)
#   .\run_tests.ps1 -Tier 3      # E2E browser (requires full stack)
# ═══════════════════════════════════════════════════════════════════════

param(
    [int]$Tier = 0
)

$ErrorActionPreference = "Continue"
$rootDir = Split-Path -Parent $MyInvocation.MyCommand.Path

Write-Host ""
Write-Host "================================================================" -ForegroundColor Cyan
Write-Host "        WISING TAX ENGINE - AUTOMATED TEST SUITE                " -ForegroundColor Cyan
Write-Host "================================================================" -ForegroundColor Cyan
Write-Host ""

# --- Tier 1: Unit Tests (pytest, no Docker) ---
if ($Tier -eq 0 -or $Tier -eq 1) {
    Write-Host "--- TIER 1: Unit Tests (spec-sync + engine logic) ---" -ForegroundColor Yellow
    Push-Location "$rootDir\wising_backend"

    Write-Host ""
    Write-Host "> Running spec-sync validation..." -ForegroundColor Green
    python -m pytest tests/test_spec_sync.py -v --tb=short

    Write-Host ""
    Write-Host "> Running Layer 0 router tests..." -ForegroundColor Green
    python -m pytest tests/test_layer0_router.py -v --tb=short

    Write-Host ""
    Write-Host "> Running India residency tests..." -ForegroundColor Green
    python -m pytest tests/test_india_residency.py -v --tb=short

    Write-Host ""
    Write-Host "> Running US residency tests..." -ForegroundColor Green
    python -m pytest tests/test_us_residency.py -v --tb=short

    Write-Host ""
    Write-Host "> Running gate evaluator tests..." -ForegroundColor Green
    python -m pytest tests/test_gate_evaluator.py -v --tb=short

    Pop-Location
    Write-Host ""
    Write-Host "Tier 1 complete." -ForegroundColor Green
    Write-Host ""
}

# --- Tier 2: API Integration Tests (requires Docker) ---
if ($Tier -eq 0 -or $Tier -eq 2) {
    Write-Host "--- TIER 2: API Integration Tests ---" -ForegroundColor Yellow
    Write-Host "  Requires: docker-compose up -d db backend" -ForegroundColor DarkGray

    $backendUp = $false
    try {
        $resp = Invoke-WebRequest -Uri "http://localhost:8000/docs" -TimeoutSec 3 -ErrorAction SilentlyContinue
        if ($resp.StatusCode -eq 200) { $backendUp = $true }
    }
    catch {
        $backendUp = $false
    }

    if (-not $backendUp) {
        Write-Host "  WARNING: Backend not running at localhost:8000. Starting with docker-compose..." -ForegroundColor Red
        Push-Location $rootDir
        docker-compose up -d db backend
        Write-Host "  Waiting 10s for services to start..." -ForegroundColor DarkGray
        Start-Sleep -Seconds 10
        Pop-Location
    }

    Push-Location "$rootDir\wising_backend"
    Write-Host ""
    Write-Host "> Running Layer 0 API E2E tests..." -ForegroundColor Green
    python -m pytest tests/test_api_layer0_e2e.py -v --tb=short
    Pop-Location

    Write-Host ""
    Write-Host "Tier 2 complete." -ForegroundColor Green
    Write-Host ""
}

# --- Tier 3: E2E Browser Tests (requires full stack) ---
if ($Tier -eq 0 -or $Tier -eq 3) {
    Write-Host "--- TIER 3: E2E Browser Tests (Playwright) ---" -ForegroundColor Yellow
    Write-Host "  Requires: docker-compose up (all services)" -ForegroundColor DarkGray

    $frontendUp = $false
    try {
        $resp = Invoke-WebRequest -Uri "http://localhost:3000" -TimeoutSec 3 -ErrorAction SilentlyContinue
        if ($resp.StatusCode -eq 200) { $frontendUp = $true }
    }
    catch {
        $frontendUp = $false
    }

    if (-not $frontendUp) {
        Write-Host "  WARNING: Frontend not running at localhost:3000." -ForegroundColor Red
        Write-Host "  Run: docker-compose up -d   (or start frontend manually)" -ForegroundColor Red
    }
    else {
        Push-Location "$rootDir\e2e"

        if (-not (Test-Path "node_modules")) {
            Write-Host ""
            Write-Host "> Installing Playwright dependencies..." -ForegroundColor Green
            npm install
            npx playwright install chromium
        }

        Write-Host ""
        Write-Host "> Running E2E wizard tests..." -ForegroundColor Green
        npx playwright test --reporter=list

        Pop-Location
    }

    Write-Host ""
    Write-Host "Tier 3 complete." -ForegroundColor Green
    Write-Host ""
}

# --- Summary ---
Write-Host "================================================================" -ForegroundColor Cyan
Write-Host "                    TEST RUN COMPLETE                           " -ForegroundColor Cyan
Write-Host "================================================================" -ForegroundColor Cyan
