$ErrorActionPreference = "Continue"

$work = Join-Path $env:TEMP "procurement_access"
$db = Join-Path $work "2026.accdb"
$target = "\\wsl.localhost\Ubuntu-26.04\home\xinreal\procurement\resources_content\access"
if (-not (Test-Path -LiteralPath $target)) { New-Item -ItemType Directory -Force -Path $target | Out-Null }

$acc = New-Object -ComObject Access.Application
$acc.Visible = $false
try { $acc.AutomationSecurity = 3 } catch { }
$acc.OpenCurrentDatabase($db, $false)

$report = @()
foreach ($td in $acc.CurrentDb.TableDefs) {
    $name = [string]$td.Name
    if ($name.StartsWith("MSys") -or $name.StartsWith("~")) { continue }
    $connect = ""
    try { $connect = [string]$td.Connect } catch { }
    $linked = $connect -ne ""
    $count = -1
    try {
        $rs = $acc.CurrentDb.OpenRecordset("SELECT COUNT(*) AS n FROM [" + $name + "]", 4)
        if (-not $rs.EOF) { $count = [int]$rs.Fields.Item(0).Value }
        $rs.Close()
    } catch {
        $count = -2
    }
    $report += ("{0} | linked={1} | count={2} | {3}" -f $name, $linked, $count, $connect)
}
$report | Set-Content -LiteralPath (Join-Path $target "tables.txt") -Encoding UTF8

$acc.CloseCurrentDatabase()
$acc.Quit()
[System.Runtime.InteropServices.Marshal]::ReleaseComObject($acc) | Out-Null
Write-Output ("tables: " + $report.Count)
