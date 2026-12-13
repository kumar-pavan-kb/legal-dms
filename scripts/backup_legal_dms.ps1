$ErrorActionPreference = "Stop"
$RepoRoot = Split-Path -Parent $PSScriptRoot
$Timestamp = Get-Date -Format "yyyy-MM-dd_HH-mm"
$BackupDir = Join-Path $RepoRoot "backups\$Timestamp"
New-Item -ItemType Directory -Force -Path $BackupDir | Out-Null
Push-Location $RepoRoot
try {
    docker compose exec -T postgres pg_dump -U admin -d legal_docs_db -F c -f /tmp/legal_docs_db.dump
    docker compose cp postgres:/tmp/legal_docs_db.dump "$BackupDir\legal_docs_db.dump"
    docker compose exec -T postgres rm -f /tmp/legal_docs_db.dump
    New-Item -ItemType Directory -Force -Path "$BackupDir\seaweedfs_data" | Out-Null
    docker compose cp seaweedfs:/data/. "$BackupDir\seaweedfs_data"
    Get-ChildItem -Path (Join-Path $RepoRoot "backups") -Directory | Where-Object { $_.CreationTime -lt (Get-Date).AddDays(-14) } | Remove-Item -Recurse -Force
    Write-Host "Backup completed: $BackupDir"
} finally {
    Pop-Location
}
