# Builds every task's main.tex into main.pdf with XeLaTeX (Thai needs it).
# Run from anywhere:  powershell -ExecutionPolicy Bypass -File build.ps1
# Build one task only: ... -File build.ps1 task1-comparative-test
# Runs xelatex twice so section references resolve (latexmk needs Perl).
param([string]$Only = "")

$root = $PSScriptRoot
$tasks = Get-ChildItem -Path $root -Directory -Filter "task*" |
    Where-Object { $Only -eq "" -or $_.Name -eq $Only }

foreach ($t in $tasks) {
    Write-Host "== $($t.Name)"
    Push-Location $t.FullName
    try {
        $ok = $true
        foreach ($pass in 1, 2) {
            xelatex -interaction=nonstopmode -halt-on-error main.tex | Out-Null
            if ($LASTEXITCODE -ne 0) { $ok = $false; break }
        }
        if ($ok) {
            Write-Host "   ok -> $($t.FullName)\main.pdf"
            Remove-Item main.aux, main.out, main.toc -ErrorAction SilentlyContinue
        } else { Write-Host "   FAILED, see $($t.FullName)\main.log" }
    } finally { Pop-Location }
}
