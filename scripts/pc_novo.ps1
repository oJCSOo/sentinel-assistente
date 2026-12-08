# Prepara um PC novo para continuar o SENTINEL.
# Uso:  powershell -ExecutionPolicy Bypass -File scripts\pc_novo.ps1
#       powershell -ExecutionPolicy Bypass -File scripts\pc_novo.ps1 -Destino "D:\Sentinel2"
#
# Etapas: identidade -> programas -> GitHub -> clone -> dependencias -> testes -> abrir.
# Nada e feito antes da senha de identidade ser confirmada.

param(
    [string]$Destino = (Join-Path $env:USERPROFILE "Documents\Sentinel2"),
    [string]$Repo = "oJCSOo/sentinel-assistente"
)

$ErrorActionPreference = "Continue"
$raiz = Split-Path -Parent $PSScriptRoot

$CaminhosConhecidos = @{
    "gh"  = @("C:\Program Files\GitHub CLI\gh.exe", "$env:LOCALAPPDATA\GitHubCLI\bin\gh.exe")
    "git" = @("C:\Program Files\Git\cmd\git.exe", "$env:LOCALAPPDATA\Programs\Git\cmd\git.exe")
}

function Passo($n, $texto) { Write-Host ""; Write-Host "[$n] $texto" -ForegroundColor Cyan }
function Ok($texto) { Write-Host "    OK  $texto" -ForegroundColor Green }
function Aviso($texto) { Write-Host "    !   $texto" -ForegroundColor Yellow }
function Falha($texto) { Write-Host "    X   $texto" -ForegroundColor Red }

function Atualizar-Path {
    $m = [Environment]::GetEnvironmentVariable("Path", "Machine")
    $u = [Environment]::GetEnvironmentVariable("Path", "User")
    $env:Path = "$m;$u"
}

function Achar-Programa($teste) {
    $cmd = Get-Command $teste -ErrorAction SilentlyContinue
    if ($cmd) { return $cmd.Source }
    foreach ($p in $CaminhosConhecidos[$teste]) {
        if ($p -and (Test-Path $p)) { return $p }
    }
    return $null
}

function Garantir-Programa($nome, $pacote, $teste) {
    $caminho = Achar-Programa $teste
    if ($caminho) { Ok "$nome presente"; return $caminho }
    if (-not (Get-Command winget -ErrorAction SilentlyContinue)) {
        Falha "$nome ausente e o winget nao esta disponivel. Instale manualmente."
        return $null
    }
    Aviso "instalando $nome..."
    winget install --id $pacote -e --accept-source-agreements --accept-package-agreements --disable-interactivity | Out-Null
    Atualizar-Path
    $caminho = Achar-Programa $teste
    if ($caminho) { Ok "$nome instalado" } else { Falha "$nome nao ficou disponivel" }
    return $caminho
}

Write-Host "SENTINEL - preparacao de PC novo" -ForegroundColor White
Write-Host "Destino: $Destino"

# 1. Identidade ---------------------------------------------------------------
Passo 1 "Confirmando que e voce"
$python = Achar-Programa "python"
if (-not $python) {
    Falha "Python nao encontrado. Instale o Python 3.10+ e rode este script de novo."
    exit 1
}
$checagem = Join-Path $raiz "scripts\checar_identidade.py"
& $python $checagem | Out-Host
if ($LASTEXITCODE -ne 0) {
    # Acesso ainda nao liberado: pede a senha e segue sozinho, sem precisar de "OK".
    Aviso "acesso ainda nao liberado neste PC"
    & $python (Join-Path $raiz "scripts\verificar_identidade.py")
    if ($LASTEXITCODE -ne 0) {
        Write-Host ""
        Falha "Senha nao confirmada. Nenhuma alteracao foi feita neste PC."
        exit 1
    }
}
Ok "identidade confirmada"

# 2. Programas ---------------------------------------------------------------
Passo 2 "Verificando programas"
$git = Garantir-Programa "Git" "Git.Git" "git"
Atualizar-Path
$gh = Garantir-Programa "GitHub CLI" "GitHub.cli" "gh"
if (-not $git -or -not $gh) { Falha "Faltam programas obrigatorios."; exit 1 }

# 3. GitHub ------------------------------------------------------------------
Passo 3 "Entrando no GitHub"
$statusGh = & $gh auth status 2>&1 | Out-String
if ($statusGh -match "Logged in") {
    Ok "GitHub ja conectado"
} else {
    Aviso "autorize no navegador (codigo temporario)"
    & $gh auth login --hostname github.com --git-protocol https --web --scopes repo
    if ($LASTEXITCODE -ne 0) { Falha "login do GitHub nao concluido."; exit 1 }
    Ok "GitHub conectado"
}

# 4. Repositorio -------------------------------------------------------------
Passo 4 "Baixando o projeto"
if (Test-Path (Join-Path $Destino ".git")) {
    Push-Location $Destino
    $saidaGit = & $git pull --ff-only 2>&1 | Out-String
    Pop-Location
    if ($LASTEXITCODE -ne 0) { Aviso "git pull:"; Write-Host $saidaGit }
    Ok "projeto atualizado em $Destino"
} else {
    $saidaGit = & $git clone "https://github.com/$Repo.git" $Destino 2>&1 | Out-String
    if (-not (Test-Path (Join-Path $Destino "sentinel.py"))) {
        Falha "clone falhou:"
        Write-Host $saidaGit
        exit 1
    }
    Ok "projeto baixado em $Destino"
}

# 5. Dependencias ------------------------------------------------------------
Passo 5 "Instalando dependencias Python"
Push-Location $Destino
& $python -m pip install --quiet --disable-pip-version-check -r requirements.txt
$pipOk = $LASTEXITCODE
Pop-Location
if ($pipOk -ne 0) { Aviso "pip retornou erro; veja a mensagem acima." } else { Ok "dependencias prontas" }

# 6. Testes ------------------------------------------------------------------
Passo 6 "Rodando os testes"
Push-Location $Destino
$saida = & $python -m unittest discover -s tests 2>&1 | Out-String
Pop-Location
if ($saida -match "OK") { Ok "testes passaram" } else { Aviso "testes com problema:"; Write-Host $saida }

# 7. Abrir -------------------------------------------------------------------
Passo 7 "Abrindo o Sentinel"
$abridor = Join-Path $Destino "scripts\abrir_sentinel.ps1"
if (Test-Path $abridor) {
    & powershell -NoProfile -ExecutionPolicy Bypass -File $abridor | Out-Host
} else {
    $pyw = Join-Path (Split-Path $python) "pythonw.exe"
    if (-not (Test-Path $pyw)) { $pyw = $python }
    $cmd = 'start "" "' + $pyw + '" "' + (Join-Path $Destino "sentinel.py") + '"'
    Invoke-CimMethod -ClassName Win32_Process -MethodName Create -Arguments @{
        CommandLine = $cmd; CurrentDirectory = $Destino
    } | Out-Null
    Ok "Sentinel iniciado"
}

Write-Host ""
Ok "Tudo pronto. Abra a pasta $Destino no OpenCode."
Write-Host "O agente le ESTADO.md e AGENTS.md e continua de onde paramos."
