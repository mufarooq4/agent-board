# Builds docs\Agent-Board-Presentation.pdf from docs\presentation.html using Chrome or Edge (headless).
# Run from PowerShell:  powershell -ExecutionPolicy Bypass -File D:\projects\agent-board\docs\build-pdf.ps1

$here = Split-Path -Parent $MyInvocation.MyCommand.Path
$html = Join-Path $here "presentation.html"
$pdf  = Join-Path $here "Agent-Board-Presentation.pdf"

$candidates = @(
  "$env:ProgramFiles\Google\Chrome\Application\chrome.exe",
  "${env:ProgramFiles(x86)}\Google\Chrome\Application\chrome.exe",
  "$env:LOCALAPPDATA\Google\Chrome\Application\chrome.exe",
  "${env:ProgramFiles(x86)}\Microsoft\Edge\Application\msedge.exe",
  "$env:ProgramFiles\Microsoft\Edge\Application\msedge.exe"
)
$browser = $candidates | Where-Object { $_ -and (Test-Path $_) } | Select-Object -First 1
if (-not $browser) { Write-Error "Chrome or Edge not found. Open presentation.html and use Ctrl+P > Save as PDF."; exit 1 }

$url = "file:///" + ($html -replace '\\', '/')
Write-Host "Using $browser"
& $browser --headless=new --disable-gpu --no-pdf-header-footer --print-to-pdf-no-header `
  --virtual-time-budget=8000 --allow-file-access-from-files "--print-to-pdf=$pdf" $url | Out-Null
Start-Sleep -Seconds 2
if (Test-Path $pdf) { Write-Host "PDF ready: $pdf"; Start-Process $pdf } else { Write-Error "PDF was not created." }
