param(
    [Parameter(Mandatory=$true)][string]$PythonBin,
    [string]$Pass = 'report_review'
)
$ErrorActionPreference = 'Stop'
$reportRoot = (Resolve-Path (Join-Path $PSScriptRoot '..\..')).Path
$reportTemp = Join-Path $reportRoot 'tmp\final_report'
New-Item -ItemType Directory -Force -Path $reportTemp | Out-Null
$uniqueCopy = Join-Path $reportTemp ($Pass + '-' + [guid]::NewGuid().ToString('N') + '.docx')
$pdfOutput = Join-Path $reportTemp ($Pass + '.pdf')
Copy-Item -LiteralPath (Join-Path $reportRoot 'output\report\CSE498R_Final_Report.docx') -Destination $uniqueCopy
$reportWord = New-Object -ComObject Word.Application
$reportWord.Visible = $false
$reportWord.DisplayAlerts = 0
try {
    $reportDocument = $reportWord.Documents.Open($uniqueCopy, $false, $true)
    $reportDocument.ExportAsFixedFormat($pdfOutput, 17)
    try { $reportDocument.Close(0) } catch {}
} finally {
    try { $reportWord.Quit() } catch {}
}
& $PythonBin (Join-Path $PSScriptRoot 'review_report.py') $pdfOutput
if ($LASTEXITCODE -ne 0) { throw 'Report pagination and raster checks failed' }
