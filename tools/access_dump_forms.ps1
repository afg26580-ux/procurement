$ErrorActionPreference = "Continue"

$work = Join-Path $env:TEMP "procurement_access"
$db = Join-Path $work "2026.accdb"
$target = "\\wsl.localhost\Ubuntu-26.04\home\xinreal\procurement\resources_content\access"

if (-not (Test-Path -LiteralPath $db)) {
    Copy-Item -LiteralPath "\\wsl.localhost\Ubuntu-26.04\home\xinreal\procurement\resources_content\2026.accdb" -Destination $db -Force
}

$acc = New-Object -ComObject Access.Application
$acc.Visible = $false
try { $acc.AutomationSecurity = 3 } catch { }
$acc.OpenCurrentDatabase($db, $false)

$forms = @()
$summary = @()
$all = New-Object System.Collections.ArrayList
foreach ($f in $acc.CurrentProject.AllForms) { $forms += $f.Name }

foreach ($name in $forms) {
    $entry = [ordered]@{
        name   = $name
        caption = ""
        recordSource = ""
        hasModule = $false
        controls = @()
    }
    try {
        $acc.DoCmd.OpenForm($name, 1)
    } catch {
        $summary += "$name | OPEN_FAILED"
        continue
    }
    try {
        $form = $acc.Forms.Item($name)
        try { $entry.caption = [string]$form.Caption } catch { }
        try { $entry.recordSource = [string]$form.RecordSource } catch { }
        try { $entry.hasModule = [bool]$form.HasModule } catch { }
        $entry.width = [int]$form.Width
        $entry.height = [int]$form.Height

        foreach ($c in $form.Controls) {
            $ctl = [ordered]@{}
            try { $ctl.name = [string]$c.Name } catch { $ctl.name = "" }
            try { $ctl.type = [int]$c.ControlType } catch { $ctl.type = 0 }
            try { $ctl.source = [string]$c.ControlSource } catch { $ctl.source = "" }
            try { $ctl.caption = [string]$c.Caption } catch { $ctl.caption = "" }
            try { $ctl.left = [int]$c.Left } catch { $ctl.left = 0 }
            try { $ctl.top = [int]$c.Top } catch { $ctl.top = 0 }
            try { $ctl.width = [int]$c.Width } catch { $ctl.width = 0 }
            try { $ctl.height = [int]$c.Height } catch { $ctl.height = 0 }
            try { $ctl.rowsource = [string]$c.RowSource } catch { }
            $entry.controls += $ctl
        }
    } catch {
        $entry.caption = "READ_FAILED: " + $_.Exception.Message
    }
    try { $acc.DoCmd.Close($name, 0) } catch { }
    $summary += ("{0} | {1} | {2} | {3} controls" -f $name, $entry.caption, $entry.recordSource, $entry.controls.Count)
    [void]$all.Add([pscustomobject]$entry)
}

New-Item -ItemType Directory -Force -Path $target | Out-Null
$all.ToArray() | ConvertTo-Json -Depth 8 | Set-Content -LiteralPath (Join-Path $target "forms.json") -Encoding UTF8
$summary | Set-Content -LiteralPath (Join-Path $target "forms_summary.txt") -Encoding UTF8
$modules = @()
foreach ($m in $acc.CurrentProject.AllModules) { $modules += $m.Name }
$modules | Set-Content -LiteralPath (Join-Path $target "modules.txt") -Encoding UTF8

$acc.CloseCurrentDatabase()
$acc.Quit()
[System.Runtime.InteropServices.Marshal]::ReleaseComObject($acc) | Out-Null
Write-Output ("forms dumped: " + $forms.Count + " | modules: " + $modules.Count)
