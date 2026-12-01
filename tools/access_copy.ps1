$ErrorActionPreference = "Stop"
[Console]::OutputEncoding = [System.Text.Encoding]::UTF8

$src = '\\wsl.localhost\Ubuntu-26.04\home\xinreal\procurement\resources_content\2026.accdb'
$dir = Join-Path $env:TEMP 'procurement_access'
New-Item -ItemType Directory -Force -Path $dir | Out-Null
$dst = Join-Path $dir '2026.accdb'
Copy-Item -LiteralPath $src -Destination $dst -Force
"copied to $dst ($((Get-Item -LiteralPath $dst).Length) bytes)"
