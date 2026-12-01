$ErrorActionPreference = "Continue"

Get-Process MSACCESS -ErrorAction SilentlyContinue | Stop-Process -Force -ErrorAction SilentlyContinue

$work = Join-Path $env:TEMP "procurement_access"
$db = Join-Path $work "2026.accdb"
Write-Output ("db exists: " + (Test-Path -LiteralPath $db))

$acc = New-Object -ComObject Access.Application
$acc.Visible = $false
try { $acc.AutomationSecurity = 3 } catch { }

try {
    $acc.OpenCurrentDatabase($db, $false)
} catch {
    Write-Output ("open error: " + $_.Exception.Message)
    exit 1
}

Write-Output ("current db: " + $acc.CurrentDb.Name)
try {
    Write-Output ("tabledefs: " + $acc.CurrentDb.TableDefs.Count)
} catch {
    Write-Output ("tabledefs error: " + $_.Exception.Message)
}

$n = 0
foreach ($td in $acc.CurrentDb.TableDefs) {
    $n++
    if ($n -le 12) {
        $c = ""
        try { $c = [string]$td.Connect } catch { }
        Write-Output ("  " + $td.Name + " | " + $c)
    }
}
Write-Output ("iterated: " + $n)

$acc.CloseCurrentDatabase()
$acc.Quit()
[System.Runtime.InteropServices.Marshal]::ReleaseComObject($acc) | Out-Null
Write-Output "done"
