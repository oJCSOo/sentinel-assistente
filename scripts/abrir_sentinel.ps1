# Abre o Sentinel destacado do processo atual (sobrevive ao terminal/agente).
$raiz = Split-Path -Parent $PSScriptRoot
$py = (Get-Command python -ErrorAction SilentlyContinue).Source
if (-not $py) {
    Write-Error "Python nao encontrado."
    exit 1
}
$real = & $py -c "import sys; print(sys.executable)" 2>$null
if ($real) {
    $pyw = Join-Path (Split-Path $real.Trim()) "pythonw.exe"
    if (Test-Path $pyw) { $py = $pyw } else { $py = $real.Trim() }
}
$script = Join-Path $raiz "sentinel.py"
$cmd = '"' + $py + '" "' + $script + '"'
$r = Invoke-CimMethod -ClassName Win32_Process -MethodName Create -Arguments @{
    CommandLine = $cmd
    CurrentDirectory = $raiz
}
if ($r.ReturnValue -ne 0) {
    Write-Error "Falha ao abrir o Sentinel (codigo $($r.ReturnValue))."
    exit 1
}
"Sentinel iniciado (PID $($r.ProcessId))."
