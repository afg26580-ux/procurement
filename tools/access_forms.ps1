$ErrorActionPreference = "Continue"

$source = "\\wsl.localhost\Ubuntu-26.04\home\xinreal\procurement\resources_content\2026.accdb"
$work = Join-Path $env:TEMP "procurement_access"
New-Item -ItemType Directory -Force -Path $work | Out-Null
$db = Join-Path $work "2026.accdb"
Copy-Item -LiteralPath $source -Destination $db -Force
Write-Output "copied: $db"

try {
    $acc = New-Object -ComObject Access.Application
} catch {
    Write-Output "ACCESS_COM_UNAVAILABLE"
    exit 2
}

Write-Output ("access version: " + $acc.Version)
$acc.Visible = $false
try { $acc.AutomationSecurity = 3 } catch { }

try {
    $acc.OpenCurrentDatabase($db, $false)
} catch {
    Write-Output ("OPEN_FAILED: " + $_.Exception.Message)
    exit 3
}

$names = @()
foreach ($f in $acc.CurrentProject.AllForms) { $names += $f.Name }
$names | Set-Content -LiteralPath (Join-Path $work "forms.txt") -Encoding UTF8
Write-Output ("forms: " + $names.Count + " -> " + (Join-Path $work "forms.txt"))

$acc.CloseCurrentDatabase()
$acc.Quit()
[System.Runtime.InteropServices.Marshal]::ReleaseComObject($acc) | Out-Null
Write-Output "done"
