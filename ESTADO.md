# ESTADO ATUAL — SENTINEL

**Atualizado:** 2026-12-07 (sessão no PC de ajustes — Gessica)
**Versão:** `0.1.3-alpha.1` (UI nova em desenvolvimento)
**Branch:** `master`
**Tags:** `v0.0.1-baseline`, `v0.1.0-alpha.1`, `v0.1.2-alpha.1`, `v0.1.3-alpha.1`
**GitHub:** [oJCSOo/sentinel-assistente](https://github.com/oJCSOo/sentinel-assistente) (privado) — `origin`, branch `master`, tags enviadas.

## O que está pronto

- **Confirmação de identidade por senha** (`security/identidade.json`, só hash PBKDF2
  com 600 mil iterações; token temporário de 15 min em `security/.verificado`).
- **`scripts/pc_novo.ps1`**: prepara PC novo em 7 passos (identidade → programas →
  GitHub → clone → dependências → testes → abrir o Sentinel). Testado ponta a ponta.
- `scripts/abrir_sentinel.ps1`: abre o Sentinel desacoplado do terminal.
- Pacote modular `sentinel_app/` (core, platform, tools, ai, game, ui).
- Interface Tkinter escura/tecnológica: barra lateral, medidores de CPU/RAM,
  título do Windows escuro, rolagem própria e placeholder.
- Frase "Tudo roda no seu PC" removida da interface, onboarding e docs.
- Auditoria em `%USERPROFILE%\Sentinel\auditoria.jsonl` + comando `auditoria`.
- Fallback amigável quando o modelo do Ollama não está instalado.
- Config migrado (`schema_version: 2`), versão unificada.
- 13 testes automatizados passando.
- Entrega portátil em `C:\Users\COORD\Documents\Sentinel_para_levar`
  (zip completo + bundle Git + LEIA-ME).

## UI nova (sessão de 2026-12-07)

- Módulo `sentinel_app/ui/visual.py` (Tkinter + PIL), separado da lógica.
- Fundo crepuscular gerado por código; cards de vidro arredondados desenhados
  com PIL (3x + redução = sem serrilhado) e compostos sobre o fundo.
- Orbe central com anel gradiente e barras animadas.
- Painéis: Sistema (CPU/RAM/Disco), Atalhos, Sentinel (conversa) e entrada pílula.
- Abre **maximizado** e recalcula o layout no redimensionamento.
- `sentinel.py` declara DPI awareness antes de criar a janela (texto nítido).
- Registro completo da sessão: [`docs/sessao-2026-12-07.md`](docs/sessao-2026-12-07.md).
- Histórico de conversas: [`CHAT.md`](CHAT.md).


## Visão: acesso total, multi-máquina

Pedido explícito do usuário (2026-12-07):

- Sentinel instalado em **todas as máquinas** onde a IA estiver.
- **Sem restrição por ação**: pesquisar, abrir/executar programas, capturar tela,
  **criar imagens** e o que mais existir.
- Acesso remoto às máquinas "quando eu quiser".

O que isso exige (arquitetura):

1. **Agente local** em cada PC (serviço/bandeja) que executa as ações.
2. **Canal seguro** entre máquinas: LAN, Tailscale/WireGuard ou servidor próprio.
3. **Modo de permissões "total"** liberado pela identidade (mantendo auditoria).
4. **Geração de imagem**: motor local (ex.: ComfyUI/Stable Diffusion) ou API.
5. **Controle remoto** opcional: RustDesk/AnyDesk, ou RDP via Tailscale.

Risco: sem restrições, um erro pode comprometer a máquina. Manter auditoria em
`%USERPROFILE%\Sentinel\auditoria.jsonl` e um "botão de pânico" para revogar acesso.


## Pendente imediato

- **UI nova em andamento** (`sentinel_app/ui/visual.py`): dashboard translúcido,
  maximizado, com orbe animado. Base já funcional; falta refinar e validar.
- **Splash de identidade** (pedido explícito): abrir mostrando **só o orbe**
  animado em fundo preto; após confirmar a identidade, tocar uma **animação de
  desbloqueio** que nasce no círculo e revela o dashboard.
- **Contexto local** (nova etapa, não "versão futura"): localização, temperatura
  / previsão do tempo e "o que está acontecendo hoje" na cidade (notícias/eventos).
- Corrigir o nome do perfil (está "Oi"; saudação aparece "Olá, Oi.").
- Alpha 0.2: abstração multi-provedor de IA e memória/contexto (depois do acima).

## Fluxo de continuidade

- `AGENTS.md` manda ler este arquivo no início de cada sessão.
- Ao ouvir "continuar depois", "em outro lugar" ou similar: atualizar este estado,
  rodar testes, `git add -A && git commit` e `git push`.
- Abrir o OpenCode na pasta do projeto (`Sentinel2`) para carregar o `AGENTS.md`.

## PC novo (pedido do Jonatha)

Quando ele disser "estou em um PC novo":

1. Pedir a senha e rodar `python scripts\verificar_identidade.py`.
2. Confirmar com `python scripts\checar_identidade.py` (precisa dizer `OK`).
3. Só então rodar `powershell -ExecutionPolicy Bypass -File scripts\pc_novo.ps1`.
4. Mostrar o resultado e abrir o Sentinel para ele ver.

Sem `OK` na identidade, **nada** é instalado, clonado ou aberto.

> A senha atual é curta. Recomendar `python scripts\definir_senha.py` com uma
> frase longa (12+ caracteres), porque o hash fica no repositório privado.


## Preferências do usuário

- Respostas curtas, sem textão.
- Confirmação visual (antes/depois) a cada mudança.
- Não inventar integrações nem prometer acesso grátis a serviços pagos.
- Nunca armazenar senha do Windows em texto puro.

## Como rodar

```bat
cd C:\Sentinel2
python sentinel.py
```

Dependências: `pip install -r requirements.txt`.
Testes: `python -m unittest discover -s tests -v`.

## Como continuar em outro PC

1. Instalar Python 3.10+ e OpenCode Desktop.
2. `git clone <url-do-repositorio> Sentinel2`
3. `cd Sentinel2`
4. `pip install -r requirements.txt`
5. `python sentinel.py`

Ao abrir o OpenCode na pasta clonada, ler este arquivo primeiro.

## Histórico recente

- `b86bcf7` — remove "no seu PC" dos textos de onboarding, docstring e README.
- `6bdcd12` — interface escura/tecnológica, título escuro, rolagem própria.
- `9bdf948` — corrige aviso de IA nas boas-vindas.
- `6ff83cc` — Alpha 0.1: pacote modular, auditoria, correções e testes.
- `bcd7888` — baseline do estado encontrado.

## Registros de sessão

- [`docs/sessao-2026-12-07.md`](docs/sessao-2026-12-07.md) — PC de ajustes,
  UI nova (dashboard), correções de DPI/tela e pendências combinadas.
