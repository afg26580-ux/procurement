param([string]$Db = "$env:TEMP\procurement_access\2026.accdb")

$ErrorActionPreference = "Stop"
[Console]::OutputEncoding = [System.Text.Encoding]::UTF8

$conn = New-Object System.Data.OleDb.OleDbConnection("Provider=Microsoft.ACE.OLEDB.16.0;Data Source=$Db;Persist Security Info=False;")
$conn.Open()

$tables = @($conn.GetSchema("Tables") |
    Where-Object { $_.TABLE_TYPE -eq "TABLE" } |
    ForEach-Object { $_.TABLE_NAME })

"file: $Db"
"tables: $($tables.Count)"
foreach ($t in $tables) {
    $cmd = $conn.CreateCommand()
    $cmd.CommandText = "SELECT COUNT(*) FROM [$t]"
    $rows = $cmd.ExecuteScalar()
    $cols = @($conn.GetSchema("Columns") |
        Where-Object { $_.TABLE_NAME -eq $t } |
        Sort-Object ORDINAL_POSITION |
        ForEach-Object { $_.COLUMN_NAME })
    "[$t] rows=$rows cols=$($cols.Count)"
    "    " + ($cols -join " | ")
}
$conn.Close()
