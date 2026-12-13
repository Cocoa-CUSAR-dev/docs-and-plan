# Builds the two researcher flashcard sets from flashcards.tex:
#   flashcards-set1-AB.pdf  (system A first)
#   flashcards-set2-BA.pdf  (system B first)
# Run: powershell -ExecutionPolicy Bypass -File build-flashcards.ps1
Push-Location $PSScriptRoot
try {
    $sets = @(
        @{ Job = "flashcards-set1-AB"; Pre = "" },
        @{ Job = "flashcards-set2-BA"; Pre = "\def\BFIRST{}" }
    )
    foreach ($s in $sets) {
        xelatex -interaction=nonstopmode -halt-on-error -jobname="$($s.Job)" "$($s.Pre)\input{flashcards.tex}" | Out-Null
        if ($LASTEXITCODE -eq 0) {
            Write-Host "ok -> $($s.Job).pdf"
            Remove-Item "$($s.Job).aux", "$($s.Job).log" -ErrorAction SilentlyContinue
        } else { Write-Host "FAILED, see $($s.Job).log" }
    }
} finally { Pop-Location }
