# Recalculate a workbook in Excel (hidden) and print the values of the named cells.
# Usage: excel_recalc.ps1 <path.xlsx> "Sheet1!B10;Sheet2!B12"
# Used by the Phase 5 pair audit (coffee.scenarios.crosscheck). Opens no window and saves the
# recalculated workbook so its cached values match Excel's own arithmetic.
param([Parameter(Mandatory = $true)][string]$Path, [Parameter(Mandatory = $true)][string]$Cells)
$ErrorActionPreference = 'Stop'
$xl = New-Object -ComObject Excel.Application
$xl.Visible = $false
$xl.DisplayAlerts = $false
try {
    $wb = $xl.Workbooks.Open((Resolve-Path $Path).Path)
    $xl.CalculateFull()
    $vals = foreach ($c in $Cells.Split(';')) {
        $sheet, $addr = $c.Split('!')
        $v = $wb.Worksheets.Item($sheet).Range($addr).Value2
        [string]::Format([System.Globalization.CultureInfo]::InvariantCulture, '{0:R}', [double]$v)
    }
    $wb.Save()
    $wb.Close($false)
    $vals -join ';'
}
finally {
    $xl.Quit()
    [void][System.Runtime.InteropServices.Marshal]::ReleaseComObject($xl)
}
