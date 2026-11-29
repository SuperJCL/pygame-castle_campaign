<#
Export the presentation to PDF with Microsoft PowerPoint, then save the six-slide overview picture.

  powershell -NoProfile -ExecutionPolicy Bypass -File tools/docs_build/export_deck_pdf.ps1 [-Pptx <deck.pptx>] [-Pdf <out.pdf>] [-Overview <out.png>] [-Python <python>]

Defaults: docs/presentation/Castle_Siege_Presentation.pptx -> Castle_Siege_Presentation.pdf and
Castle_Siege_Presentation_overview.png in the same folder. Needs Windows with PowerPoint (tested with
PowerPoint 2021, version 16.0) and, for the overview, a Python with PyMuPDF (requirements.txt here).
#>
param(
    [string]$Pptx = "",
    [string]$Pdf = "",
    [string]$Overview = "",
    [string]$Python = "python"
)
$ErrorActionPreference = "Stop"
$root = (Resolve-Path (Join-Path $PSScriptRoot "..\..")).Path
$folder = Join-Path $root "docs\presentation"
if (-not $Pptx) { $Pptx = Join-Path $folder "Castle_Siege_Presentation.pptx" }
if (-not $Pdf) { $Pdf = [IO.Path]::ChangeExtension($Pptx, ".pdf") }
if (-not $Overview) { $Overview = Join-Path (Split-Path $Pdf) "Castle_Siege_Presentation_overview.png" }
$Pptx = [IO.Path]::GetFullPath($Pptx)
$Pdf = [IO.Path]::GetFullPath($Pdf)
$Overview = [IO.Path]::GetFullPath($Overview)

$app = New-Object -ComObject PowerPoint.Application
try {
    $deck = $app.Presentations.Open($Pptx, $true, $false, $false)   # read-only, untitled: no, no window
    $deck.SaveAs($Pdf, 32)                                          # 32 = ppSaveAsPDF
    "PDF: {0} slides -> {1}" -f $deck.Slides.Count, $Pdf
    $deck.Close()
} finally {
    $app.Quit()
    [System.Runtime.InteropServices.Marshal]::ReleaseComObject($app) | Out-Null
}
& $Python (Join-Path $PSScriptRoot "deck_overview.py") $Pdf $Overview
if ($LASTEXITCODE -ne 0) { throw "deck_overview.py failed" }
