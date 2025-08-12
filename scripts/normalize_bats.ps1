$ErrorActionPreference = 'Stop'

$files = @(
  'start.bat',
  'run_backend.bat',
  'simple_start.bat',
  'simple_test.bat',
  'test.bat',
  'setup.bat',
  'restart_with_cpu_fix.bat',
  'install_deps.bat',
  'fix_dependencies.bat',
  'fix_cuda_issues.bat',
  'fix_python313.bat',
  'StartWeb.bat'
)

foreach ($f in $files) {
  if (Test-Path -LiteralPath $f) {
    Write-Host "Normalizing $f ..."
    $raw = Get-Content -LiteralPath $f -Raw -Encoding Byte
    # Strip UTF-8 BOM if present
    if ($raw.Length -ge 3 -and $raw[0] -eq 0xEF -and $raw[1] -eq 0xBB -and $raw[2] -eq 0xBF) {
      $raw = $raw[3..($raw.Length-1)]
    }
    $text = [System.Text.Encoding]::UTF8.GetString($raw)
    # Normalize line endings to CRLF
    $text = $text -replace "\r\n|\n|\r", "`r`n"
    $utf8NoBom = New-Object System.Text.UTF8Encoding($false)
    [IO.File]::WriteAllText((Resolve-Path -LiteralPath $f), $text, $utf8NoBom)
    Write-Host "Converted $f"
  }
}

Write-Host 'Done.'


