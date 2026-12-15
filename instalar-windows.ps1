# Doble clic en instalar-windows.cmd. No necesita permisos de administrador.
$ErrorActionPreference = 'Stop'
Set-Location $PSScriptRoot
$prueba = 'import sys; sys.exit(sys.version_info < (3, 10))'

function Buscar-Python {
    $candidatos = @(@('py', '-3'), @('python'))
    foreach ($v in '313', '312', '311', '310') { $candidatos += , @("$env:LOCALAPPDATA\Programs\Python\Python$v\python.exe") }
    foreach ($c in $candidatos) {
        if (-not (Get-Command $c[0] -ErrorAction SilentlyContinue)) { continue }
        $extra = @($c | Select-Object -Skip 1)
        try { & $c[0] @extra -c $prueba 2>$null } catch { continue }
        if ($LASTEXITCODE -eq 0) { return , $c }
    }
    return $null
}

$py = Buscar-Python
if (-not $py) {
    $r = Read-Host 'Hace falta Python. ¿Lo instalo ahora con winget, el instalador de Microsoft? [S/n]'
    if ($r -match '^[nN]') { exit 1 }
    if (-not (Get-Command winget -ErrorAction SilentlyContinue)) {
        Write-Host 'Este Windows no tiene winget. Instala Python desde https://www.python.org/downloads/ y vuelve a ejecutar el instalador.'; exit 1
    }
    # --source: sin él, winget se para si la tienda de Microsoft no responde
    winget install --exact --id Python.Python.3.12 --scope user --source winget
    $py = Buscar-Python
    if (-not $py) { Write-Host 'No se ha podido instalar Python. Instálalo desde https://www.python.org/downloads/ y vuelve a ejecutar el instalador.'; exit 1 }
}
$extra = @($py | Select-Object -Skip 1)
& $py[0] @extra (Join-Path $PSScriptRoot 'app\horas.py') instalar @args
exit $LASTEXITCODE
