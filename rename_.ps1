# ============================================================
# RENAME BAITAK TO XPLORA - Complete Renaming Script
# ============================================================

param(
    [switch]$DryRun = $false
)

$ErrorActionPreference = "Stop"

Write-Host "`n============================================================" -ForegroundColor Cyan
Write-Host "BAITAK → XPLORA RENAMING TOOL" -ForegroundColor Cyan
Write-Host "============================================================`n" -ForegroundColor Cyan

if ($DryRun) {
    Write-Host "🔍 DRY RUN MODE - No changes will be made`n" -ForegroundColor Yellow
}

# ============================================================
# CONFIGURATION
# ============================================================

$projectRoot = "C:\Users\zthal\OneDrive\Documents\Baitak\baitak-search-engine"

# Define replacement patterns (order matters!)
$replacements = @(
    @{Find = 'BAITAK'; Replace = 'XPLORA'; Description = 'All caps'},
    @{Find = 'Baitak'; Replace = 'Xplora'; Description = 'Title case'},
    @{Find = 'baitak'; Replace = 'xplora'; Description = 'Lowercase'}
)

# Files to process (exclude venv, __pycache__, backups)
$filePatterns = @('*.py', '*.txt', '*.md', '*.json')

# ============================================================
# STEP 1: CREATE BACKUP
# ============================================================

Write-Host "📦 STEP 1: Creating backup..." -ForegroundColor Yellow

$timestamp = Get-Date -Format "yyyyMMdd_HHmmss"
$backupDir = Join-Path $projectRoot "BACKUP_BEFORE_XPLORA_$timestamp"

if (-not $DryRun) {
    try {
        # Backup entire project except venv
        $itemsToCopy = Get-ChildItem -Path $projectRoot -Exclude "venv", "BACKUP_*", "__pycache__", "*.pyc"
        
        New-Item -ItemType Directory -Path $backupDir -Force | Out-Null
        
        foreach ($item in $itemsToCopy) {
            Copy-Item -Path $item.FullName -Destination $backupDir -Recurse -Force
        }
        
        Write-Host "✅ Backup created: $backupDir`n" -ForegroundColor Green
    }
    catch {
        Write-Host "❌ Backup failed: $_" -ForegroundColor Red
        exit 1
    }
} else {
    Write-Host "   Would create backup at: $backupDir`n" -ForegroundColor DarkGray
}

# ============================================================
# STEP 2: FIND ALL FILES
# ============================================================

Write-Host "🔍 STEP 2: Finding files to process..." -ForegroundColor Yellow

$allFiles = @()
foreach ($pattern in $filePatterns) {
    $found = Get-ChildItem -Path $projectRoot -Filter $pattern -Recurse | 
        Where-Object { 
            $_.FullName -notmatch 'venv\\' -and 
            $_.FullName -notmatch '__pycache__' -and
            $_.FullName -notmatch 'BACKUP_' -and
            $_.FullName -notmatch '\.pyc$'
        }
    $allFiles += $found
}

$allFiles = $allFiles | Sort-Object FullName -Unique

Write-Host "   Found $($allFiles.Count) files to check`n" -ForegroundColor Cyan

# ============================================================
# STEP 3: ANALYZE FILES
# ============================================================

Write-Host "📊 STEP 3: Analyzing files..." -ForegroundColor Yellow

$filesToModify = @()
$totalMatches = 0

foreach ($file in $allFiles) {
    $content = Get-Content $file.FullName -Raw -Encoding UTF8 -ErrorAction SilentlyContinue
    
    if (-not $content) { continue }
    
    $fileMatches = 0
    foreach ($replacement in $replacements) {
        $matches = ([regex]::Matches($content, $replacement.Find, [System.Text.RegularExpressions.RegexOptions]::None)).Count
        $fileMatches += $matches
    }
    
    if ($fileMatches -gt 0) {
        $relativePath = $file.FullName.Replace($projectRoot + '\', '')
        $filesToModify += @{
            Path = $file.FullName
            RelativePath = $relativePath
            Matches = $fileMatches
        }
        $totalMatches += $fileMatches
    }
}

Write-Host "   Files to modify: $($filesToModify.Count)" -ForegroundColor Cyan
Write-Host "   Total replacements: $totalMatches`n" -ForegroundColor Cyan

# ============================================================
# STEP 4: SHOW PREVIEW
# ============================================================

Write-Host "📋 STEP 4: Preview of changes..." -ForegroundColor Yellow
Write-Host ""

$filesToModify | ForEach-Object {
    Write-Host "   $($_.RelativePath)" -ForegroundColor White -NoNewline
    Write-Host " ($($_.Matches) changes)" -ForegroundColor DarkGray
}

Write-Host ""

# ============================================================
# STEP 5: CONFIRM
# ============================================================

if (-not $DryRun) {
    Write-Host "⚠️  STEP 5: Confirmation" -ForegroundColor Yellow
    Write-Host ""
    Write-Host "   This will modify $($filesToModify.Count) files" -ForegroundColor White
    Write-Host "   Making $totalMatches replacements" -ForegroundColor White
    Write-Host "   Backup saved to: $(Split-Path $backupDir -Leaf)" -ForegroundColor White
    Write-Host ""
    
    $confirmation = Read-Host "   Continue? (yes/no)"
    
    if ($confirmation -ne 'yes') {
        Write-Host "`n❌ Operation cancelled by user" -ForegroundColor Red
        exit 0
    }
    Write-Host ""
}

# ============================================================
# STEP 6: PERFORM REPLACEMENTS
# ============================================================

Write-Host "🔄 STEP 6: Performing replacements..." -ForegroundColor Yellow
Write-Host ""

$modifiedCount = 0
$replacementCount = 0

foreach ($fileInfo in $filesToModify) {
    $file = Get-Item $fileInfo.Path
    $relativePath = $fileInfo.RelativePath
    
    try {
        $content = Get-Content $file.FullName -Raw -Encoding UTF8
        $originalContent = $content
        $fileReplacements = 0
        
        # Apply each replacement pattern
        foreach ($replacement in $replacements) {
            $before = $content
            $content = $content -replace $replacement.Find, $replacement.Replace
            
            if ($content -ne $before) {
                $matches = ([regex]::Matches($before, $replacement.Find)).Count
                $fileReplacements += $matches
            }
        }
        
        # Only write if content changed
        if ($content -ne $originalContent) {
            if (-not $DryRun) {
                Set-Content -Path $file.FullName -Value $content -Encoding UTF8 -NoNewline
            }
            
            $modifiedCount++
            $replacementCount += $fileReplacements
            
            $status = if ($DryRun) { "Would modify" } else { "✓ Modified" }
            Write-Host "   $status`: $relativePath" -ForegroundColor Green -NoNewline
            Write-Host " ($fileReplacements replacements)" -ForegroundColor DarkGray
        }
    }
    catch {
        Write-Host "   ✗ Error: $relativePath - $_" -ForegroundColor Red
    }
}

Write-Host ""

# ============================================================
# STEP 7: SUMMARY
# ============================================================

Write-Host "============================================================" -ForegroundColor Cyan
Write-Host "SUMMARY" -ForegroundColor Cyan
Write-Host "============================================================" -ForegroundColor Cyan
Write-Host ""

if ($DryRun) {
    Write-Host "🔍 DRY RUN COMPLETE" -ForegroundColor Yellow
    Write-Host ""
    Write-Host "   Files that would be modified: $modifiedCount" -ForegroundColor White
    Write-Host "   Replacements that would be made: $replacementCount" -ForegroundColor White
    Write-Host ""
    Write-Host "   Run without -DryRun flag to apply changes" -ForegroundColor Cyan
} else {
    Write-Host "✅ RENAMING COMPLETE" -ForegroundColor Green
    Write-Host ""
    Write-Host "   Files modified: $modifiedCount" -ForegroundColor White
    Write-Host "   Replacements made: $replacementCount" -ForegroundColor White
    Write-Host "   Backup location: $backupDir" -ForegroundColor White
    Write-Host ""
    Write-Host "📝 NEXT STEPS:" -ForegroundColor Yellow
    Write-Host ""
    Write-Host "   1. Test your server:" -ForegroundColor White
    Write-Host "      cd src" -ForegroundColor DarkGray
    Write-Host "      python main.py" -ForegroundColor DarkGray
    Write-Host ""
    Write-Host "   2. Check startup banner:" -ForegroundColor White
    Write-Host "      Should say: 🚀 XPLORA SEARCH ENGINE v2.2.0" -ForegroundColor DarkGray
    Write-Host ""
    Write-Host "   3. Verify health endpoint:" -ForegroundColor White
    Write-Host "      http://localhost:8000/health" -ForegroundColor DarkGray
    Write-Host ""
    Write-Host "   4. Check metrics:" -ForegroundColor White
    Write-Host "      http://localhost:8000/metrics" -ForegroundColor DarkGray
    Write-Host "      (Should show xplora_* metrics)" -ForegroundColor DarkGray
    Write-Host ""
    Write-Host "   5. Run tests:" -ForegroundColor White
    Write-Host "      pytest test_main.py -v" -ForegroundColor DarkGray
    Write-Host ""
    Write-Host "🔄 TO ROLLBACK:" -ForegroundColor Yellow
    Write-Host "   Copy files from: $backupDir" -ForegroundColor White
}

Write-Host ""
Write-Host "============================================================" -ForegroundColor Cyan
Write-Host ""