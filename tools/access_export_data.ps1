$ErrorActionPreference = "Continue"

$source = "C:\Users\ahmed\Desktop\source-data-2026.accdb"
$outDir = "\\wsl.localhost\Ubuntu-26.04\home\xinreal\procurement\resources_content\access\data"
if (-not (Test-Path -LiteralPath $outDir)) { New-Item -ItemType Directory -Force -Path $outDir | Out-Null }

$conn = New-Object -ComObject ADODB.Connection
$conn.Open("Provider=Microsoft.ACE.OLEDB.16.0;Data Source=$source;")

$tables = @()
$rs = $conn.OpenSchema(20)
while (-not $rs.EOF) {
    $name = [string]$rs.Fields.Item("TABLE_NAME").Value
    $type = [string]$rs.Fields.Item("TABLE_TYPE").Value
    if ($type -eq "TABLE" -and -not $name.StartsWith("MSys")) { $tables += $name }
    $rs.MoveNext()
}
$rs.Close()

$index = 0
$summary = @()
foreach ($table in $tables) {
    $index++
    $safe = ($table -replace '[\\/:*?"<>|]', '_')
    if ($safe -match '^\?+$') { $safe = "table_$index" }
    $file = Join-Path $outDir ("{0:d2}_{1}.json" -f $index, $safe)

    try {
        $data = $conn.Execute("SELECT * FROM [$table]")
    } catch {
        $summary += ("SKIP {0}: {1}" -f $table, $_.Exception.Message)
        continue
    }

    $cols = @()
    for ($i = 0; $i -lt $data.Fields.Count; $i++) { $cols += $data.Fields.Item($i).Name }

    $rows = New-Object System.Collections.ArrayList
    while (-not $data.EOF) {
        $row = [ordered]@{}
        for ($i = 0; $i -lt $data.Fields.Count; $i++) {
            $value = $data.Fields.Item($i).Value
            if ($value -is [System.DBNull]) { $value = $null }
            elseif ($value -is [datetime]) { $value = $value.ToString("yyyy-MM-dd HH:mm:ss") }
            elseif ($value -is [byte[]]) { $value = "<binary " + $value.Length + ">" }
            $row[$cols[$i]] = $value
        }
        $rows.Add([pscustomobject]$row) | Out-Null
        $data.MoveNext()
    }
    $data.Close()

    $payload = [ordered]@{ table = $table; columns = $cols; rows = $rows }
    $json = $payload | ConvertTo-Json -Depth 4 -Compress
    [System.IO.File]::WriteAllText($file, $json, (New-Object System.Text.UTF8Encoding($false)))
    $summary += ("{0} rows={1} cols={2} -> {3}" -f $table, $rows.Count, $cols.Count, (Split-Path $file -Leaf))
}

$summary | Set-Content -LiteralPath (Join-Path $outDir "_summary.txt") -Encoding UTF8
$conn.Close()
Write-Output ("exported " + $tables.Count + " tables")
$summary | ForEach-Object { Write-Output $_ }
