$ErrorActionPreference = "Stop"

$scriptDir = Split-Path -Parent $MyInvocation.MyCommand.Path
Set-Location $scriptDir

$pdflatex = (Get-Command pdflatex -ErrorAction SilentlyContinue | Select-Object -First 1 -ExpandProperty Source)
$bibtex = (Get-Command bibtex -ErrorAction SilentlyContinue | Select-Object -First 1 -ExpandProperty Source)

if (-not $pdflatex -or -not $bibtex) {
    $miktexBin = Join-Path $env:LocalAppData "Programs\MiKTeX\miktex\bin\x64"

    if (Test-Path (Join-Path $miktexBin "pdflatex.exe")) {
        $pdflatex = Join-Path $miktexBin "pdflatex.exe"
    }

    if (Test-Path (Join-Path $miktexBin "bibtex.exe")) {
        $bibtex = Join-Path $miktexBin "bibtex.exe"
    }
}

if (-not $pdflatex -or -not $bibtex) {
    throw "pdflatex/bibtex not found. Install MiKTeX or TeX Live and retry."
}

# Allow MiKTeX to auto-install missing packages non-interactively.
$initexmf = Join-Path (Split-Path -Parent $pdflatex) "initexmf.exe"
if (Test-Path $initexmf) {
    & $initexmf --set-config-value "[MPM]AutoInstall=1" | Out-Null
}

& $pdflatex -interaction=nonstopmode ieee_conference_paper.tex | Out-Host
& $bibtex ieee_conference_paper | Out-Host
& $pdflatex -interaction=nonstopmode ieee_conference_paper.tex | Out-Host
& $pdflatex -interaction=nonstopmode ieee_conference_paper.tex | Out-Host

Write-Host "Build complete: $scriptDir\ieee_conference_paper.pdf"
