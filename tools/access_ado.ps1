$ErrorActionPreference = "Continue"

$work = Join-Path $env:TEMP "procurement_access"
$db = Join-Path $work "2026.accdb"
$target = "\\wsl.localhost\Ubuntu-26.04\home\xinreal\procurement\resources_content\access"

Write-Output ("share reachable: " + (Test-Path -LiteralPath "\\10.51.0.90\Data\2026.accdb"))

$conn = New-Object -ComObject ADODB.Connection
try {
    $conn.Open("Provider=Microsoft.ACE.OLEDB.16.0;Data Source=$db;")
} catch {
    Write-Output ("open failed: " + $_.Exception.Message)
    exit 1
}

$lines = @()
$rs = $conn.OpenSchema(20)
while (-not $rs.EOF) {
    $name = [string]$rs.Fields.Item("TABLE_NAME").Value
    $type = [string]$rs.Fields.Item("TABLE_TYPE").Value
    if (-not $name.StartsWith("MSys")) {
        $lines += ("{0} | {1}" -f $name, $type)
    }
    $rs.MoveNext()
}
$rs.Close()
$lines | Set-Content -LiteralPath (Join-Path $target "ado_tables.txt") -Encoding UTF8
Write-Output ("tables: " + $lines.Count)

foreach ($name in @("Vendors", "Oprations", "Vendor Opration", "Perchase Orders", "Tasks", "Tasks sub", "Vendor VS Tasks")) {
    try {
        $r = $conn.Execute("SELECT COUNT(*) AS n FROM [" + $name + "]")
        Write-Output ("  " + $name + " = " + $r.Fields.Item(0).Value)
        $r.Close()
    } catch {
        Write-Output ("  " + $name + " ERROR: " + $_.Exception.Message)
    }
}

$conn.Close()
Write-Output "done"
