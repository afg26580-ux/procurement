$ErrorActionPreference = "Continue"

function Probe($label, $path) {
    Write-Output ("=== " + $label + " -> " + $path + " exists=" + (Test-Path -LiteralPath $path))
    if (-not (Test-Path -LiteralPath $path)) { return }
    $conn = New-Object -ComObject ADODB.Connection
    try {
        $conn.Open("Provider=Microsoft.ACE.OLEDB.16.0;Data Source=$path;")
    } catch {
        Write-Output ("  open failed: " + $_.Exception.Message)
        return
    }
    $tables = @()
    $rs = $conn.OpenSchema(20)
    while (-not $rs.EOF) {
        $name = [string]$rs.Fields.Item("TABLE_NAME").Value
        $type = [string]$rs.Fields.Item("TABLE_TYPE").Value
        if (-not $name.StartsWith("MSys")) { $tables += ,@($name, $type) }
        $rs.MoveNext()
    }
    $rs.Close()
    foreach ($t in $tables) {
        $count = "?"
        try {
            $r = $conn.Execute("SELECT COUNT(*) AS n FROM [" + $t[0] + "]")
            $count = [string]$r.Fields.Item(0).Value
            $r.Close()
        } catch {
            $count = "ERR"
        }
        Write-Output ("  {0,-32} {1,-10} rows={2}" -f $t[0], $t[1], $count)
    }
    $conn.Close()
}

Probe "source-data" "C:\Users\ahmed\Desktop\source-data-2026.accdb"
Probe "desktop-2026" "C:\Users\ahmed\Desktop\2026.accdb"
