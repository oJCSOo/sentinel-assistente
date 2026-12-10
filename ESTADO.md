# ESTADO ATUAL — SENTINEL

**Atualizado:** 2026-12-10 (Alpha 2.4 — fonte validada no Windows; correções do modo dono)
**Versão:** `0.2.4-alpha.1` (branch; não integrada à master)
**Branch:** `alpha-2.4/final-evolution` (base `master`)
**Tags:** `v0.0.1-baseline`, `v0.1.0-alpha.1`, `v0.1.2-alpha.1`, `v0.1.3-alpha.1`, `v0.1.4-alpha.1`, `v0.1.5-alpha.1`, `v0.1.6-alpha.1`, `v0.1.7-alpha.1`, `v0.2.0-alpha.1`
**GitHub:** [oJCSOo/sentinel-assistente](https://github.com/oJCSOo/sentinel-assistente) (privado) — `origin`, branch `master`; branches Alpha 2.1/2.3/2.4 publicadas; PRs #1 e #2 abertos.
**Base estável:** `master` · commit `2201acc` (Alpha 0.2.0-alpha.1).
**Trabalho atual:** branch `alpha-2.4/final-evolution`; interface nova, streaming com menos buffering, autodesenvolvimento assíncrono, diagnóstico local, otimizador de aplicativos e painel administrativo com leitura de código.
**Executável:** `C:\SentinelApp\Sentinel.exe` ainda em 0.2.0-alpha.1; a fonte 0.2.4 foi aberta e validada nesta máquina em 10/12. Recompilar é pendente.

## O que está pronto

- **Registro do chat em `CHAT.md`** (fio das conversas por sessão), lido no início
  de cada sessão e atualizado antes de encerrar.
- **Identidade por senha** (`security/identidade.json`, só hash PBKDF2 com 600 mil
  iterações). Digita a senha **uma vez** e o PC fica liberado **sem prazo**
  (`security/.verificado`). Revogar: `scripts/bloquear_acesso.py`.
- **`scripts/pc_novo.ps1`**: prepara PC novo em 7 passos (identidade → programas →
  GitHub → clone → dependências → testes → abrir o Sentinel). Pede a senha e
  **segue sozinho**, sem confirmação extra. Testado ponta a ponta.
- `scripts/abrir_sentinel.ps1`: abre o Sentinel desacoplado do terminal.
- **Modo dono**: a chave de administrador (qualquer caixa) reconhece o Jonatha
  como dono, libera tudo sem perguntar e ignora bloqueios. Guardada só como hash
  em `security/dono.json`; `dono off` volta às regras. A chave é mascarada na
  interface, no chat e na auditoria; a ativação lista as capacidades e os limites.
  Em modo dono, `executar <comando>` roda sem confirmação (auditado).
- **UI nova web** (`sentinel_app/ui/webapp.py` + `web/`): janela sem borda em
  pywebview/WebView2, orbe 3D em canvas, chat em tela cheia, streaming, splash de
  identidade, painel ADMIN e mensagens do usuário enviadas pelo Python para que a
  chave nunca apareça na tela. Tkinter só como reserva (`py -3 sentinel.py --tk`).
- **Diagnóstico local** (Alpha 2.3): CPU, RAM, swap, disco, uptime, bateria e top
  5 processos por RAM, com alertas e relatório JSON em `~/Sentinel/relatorios`.
- **Otimizador assistido** (Alpha 2.4): allowlist de aplicativos opcionais,
  encerramento gracioso com confirmação e auditoria; nunca força `kill` nem toca
  em processos do sistema.
- **Engenharia autônoma** (Alpha 2.4): tarefa em segundo plano, contexto por
  relevância, proposta com diff, aprovação explícita, backup e validação. Ainda
  não faz auto-commit, auto-merge, rollback pela UI nem instala dependências.
- **Leitura de código-fonte** no painel ADMIN: lista permitida de arquivos do
  projeto, somente leitura, com limite de tamanho e caminhos validados.
- **Executável**: `C:\SentinelApp\Sentinel.exe` com a interface web; a pasta
  `security/` fica ao lado do exe (token permanente, hashes copiados do pacote).
- **Contexto local** (`sentinel_app/core/contexto.py`): clima (wttr.in, cache de
  10 min e cidade automática), agenda em `agenda.json` e "meu dia" com alertas de
  disco/RAM. Comandos `clima`, `agenda`, `agendar`, `desmarcar`, `cidade`,
  `meu dia`.
- **Splash de identidade**: orbe em fundo preto, senha no próprio splash, animação
  de desbloqueio (anel verde cresce) e só então o dashboard. PC já liberado entra
  direto, sem splash.
- **IA em streaming com memória**: a resposta aparece conforme o modelo escreve.
  O Sentinel lembra da conversa atual **e das anteriores** (arquivo local
  `memoria.jsonl`; "esquecer tudo" apaga). Modelo padrão `qwen2.5:3b`,
  pré-carregado na abertura, `keep_alive` 30 min.
- **Atalhos naturais** sem IA (hora, data, abrir, pesquisar, notícias, dicas,
  diagnóstico, limpar temporários): resposta instantânea; perguntas gerais vão
  sempre para a IA.
- Pacote modular `sentinel_app/` (core, platform, tools, ai, game, ui).
- Frase "Tudo roda no seu PC" removida da interface, onboarding e docs.
- Auditoria em `%USERPROFILE%\Sentinel\auditoria.jsonl` + comando `auditoria`.
- Config migrado (`schema_version: 5`, com `cidade`), versão unificada.
- **Persona owner-first** (`sentinel_app/ai/persona.py`): prioriza os objetivos do
  proprietário, exige precisão factual, evita sermões e mantém limites de
  segurança; o mesmo prompt é usado por Ollama e provedores de nuvem.
- **59 testes automatizados** passando (núcleo, contexto, identidade, cloud,
  diagnóstico, autodesenvolvimento, otimizador, persona e ponte web).
- Versão unificada em `0.2.4-alpha.1`; config `schema_version: 5`.
- IA local: `qwen2.5:3b` de texto (padrão) e `qwen2.5:1.5b` para respostas mais rápidas.
- Registros: [`CHAT.md`](CHAT.md), [`CHANGELOG.md`](CHANGELOG.md).
- Entrega portátil em `C:\Users\COORD\Documents\Sentinel_para_levar`
  (zip completo + bundle Git + LEIA-ME).

## Desempenho medido (este PC: i3-10300, 7,4 GB, Intel UHD 630)

| Modelo | 1º pedaço | Velocidade | Carga do disco |
|---|---|---|---|
| `qwen2.5:3b` (padrão) | ~0,5 s (aquecido) | ~8 tokens/s | ~7,3 s |
| `qwen2.5:1.5b` | ~0,3 s (aquecido) | ~15 tokens/s | ~6,6 s |

Com pré-carga na abertura + `keep_alive` 30 min + streaming, a primeira resposta
começa a aparecer em menos de 1 s e o texto cresce na tela. O 3b gasta ~2,1 GB
de RAM (o PC fica em ~82% de uso); se ficar pesado, `modelo texto qwen2.5:1.5b`.

> Medição de 09/12. Em 10/12, com a máquina em uso, o `qwen2.5:3b` não exibiu
> texto em 25 s; o teste de streaming ficou inconclusivo e precisa ser repetido
> com a máquina livre, medindo o primeiro pedaço e o tempo total.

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

- **Validar a Alpha 2.4 em uso real**: streaming de resposta, engenharia autônoma
  (proposta → aprovação → backup → validação) e otimizador. Em 10/12 a UI abriu e
  o painel ADMIN foi validado; o teste de streaming ficou **inconclusivo** (o modelo
  3b não mostrou texto em 25 s) e foi interrompido a pedido do usuário, que ia jogar.
- **Não abrir a janela do Sentinel** enquanto o usuário estiver jogando; trabalho
  de bastidor deve terminar sem janela e só então avisar.
- Recompilar o `.exe` 0.2.4 com PyInstaller e instalar em `C:\SentinelApp`,
  copiando `security/identidade.json`, `dono.json` e `.verificado`; validar login
  direto e título/versão.
- Reconstruir a entrega em `C:\Users\COORD\Documents\Sentinel_para_levar`
  (zip completo 0.2.4, bundle Git e `LEIA-ME.txt`).
- **Próxima etapa de código**: comando/API `atualizar` com `git pull --ff-only`
  (prévia, testes e rollback) e edição de código pelo painel; hoje o painel apenas
  lê e a engenharia autônoma aplica com aprovação.
- **Máquina-mãe**: o usuário escolhe o dispositivo mestre; agente por PC,
  pareamento explícito por código/token, canal criptografado, comandos remotos
  auditados e botão de revogação. Nada de acesso remoto invisível.
- **Segurança da chave do dono**: a chave antiga aparece em commits antigos do
  `CHAT.md` (repositório privado). Não foi alterada sem autorização; recomendar
  `python scripts\definir_chave_dono.py` para rotacionar e nunca tornar o
  repositório público com esse histórico.
- Multi-máquina: arquitetura pretendida com um agente por PC, dispositivo mestre,
  pareamento autenticado, canal criptografado, revogação e auditoria.
- Memória de pessoas: guardar fatos objetivos com origem e contexto; não inferir
  atributos sensíveis de terceiros (por exemplo, orientação sexual).
- Identidade: nome salvo no perfil e autenticação por senha/hash não equivalem a
  reconhecimento facial ou de voz. Voz permanece adiada por falta de microfone.
  A senha atual será mantida por decisão do usuário; não trocar sem pedir.
- Contexto local evoluir: previsão de vários dias, lembretes do dia e notícias
  da cidade (sem inventar integrações).
- Modelo de visão (`qwen2.5vl:3b`) ainda não instalado — só o de texto.

## Fluxo de continuidade

- `AGENTS.md` manda ler `ESTADO.md` e `CHAT.md` no início de cada sessão.
- Ao ouvir "vamos continuar", "continuar depois", "em outro lugar" ou similar:
  atualizar estado, acrescentar a conversa ao `CHAT.md`, rodar testes,
  `git add -A && git commit` e `git push`.
- Abrir o OpenCode na pasta do projeto (`Sentinel2`) para carregar o `AGENTS.md`.

## PC novo (pedido do Jonatha)

Quando ele disser "estou em um PC novo":

1. Clonar o repositório (se ainda não existir) e rodar
   `powershell -ExecutionPolicy Bypass -File scripts\pc_novo.ps1`.
2. O script pede a senha; se ela conferir, ele **segue sozinho** — sem "OK".
3. Mostrar o resultado e abrir o Sentinel para ele ver.

Pela regra do Jonatha: **nada** é instalado, clonado ou aberto antes da senha.

> A senha atual é curta. Recomendar `python scripts\definir_senha.py` com uma
> frase longa (12+ caracteres), porque o hash fica no repositório privado.

## Preferências do usuário

- Respostas curtas, sem textão.
- Confirmação visual (antes/depois) a cada mudança.
- Não inventar integrações nem prometer acesso grátis a serviços pagos.
- Nunca armazenar senha do Windows em texto puro.
- Salvar no GitHub tudo o que for falado no chat (`CHAT.md`).
- Não abrir a janela do Sentinel enquanto o usuário estiver jogando; avisar
  quando o trabalho de bastidor terminar.

## Como rodar

```bat
cd C:\Sentinel2
py -3 sentinel.py          :: interface web (padrão)
py -3 sentinel.py --tk     :: interface Tkinter (reserva)
```

Dependências: `py -3 -m pip install -r requirements.txt` (inclui `pywebview`).
Testes: `py -3 -m unittest discover -s tests -v`.

## Como continuar em outro PC

1. Instalar Python 3.10+ e OpenCode Desktop.
2. `git clone <url-do-repositorio> Sentinel2`
3. `cd Sentinel2`
4. `pip install -r requirements.txt`
5. `python sentinel.py`

Ao abrir o OpenCode na pasta clonada, ler `ESTADO.md` e `CHAT.md` primeiro.

## Histórico recente

- `0.2.4-alpha.1` — UI nova, streaming com `chunk_size=1`, autodesenvolvimento
  assíncrono, diagnóstico local, otimizador de apps e painel admin; correção do
  mascaramento da chave do dono no chat/auditoria e 55 testes.
- `0.2.3-alpha.1` — Centro de Comando com métricas locais, alertas, top processos
  e exportação de relatório JSON.
- `0.2.0-alpha.1` — interface web (pywebview + orbe 3D + chat em tela cheia),
  contexto local (clima, agenda, "meu dia") e config v5.
- `0.1.7-alpha.1` — modo dono: chave de administrador libera tudo sem perguntar,
  identifica o Jonatha e ignora bloqueios; auditoria e chat mascarados.
- `0.1.6-alpha.1` — memória da conversa, prompt de conversa real, `qwen2.5:3b`
  em streaming, atalhos só por verbo explícito e visual neon azul/ciano.
- `0.1.5-alpha.1` — splash de identidade com orbe e desbloqueio, IA em streaming
  com `qwen2.5:1.5b` pré-carregado, atalhos naturais sem IA e config v3.
- `19aec6f` — corrige topo (ONLINE/data/hora), atalhos, placeholder e nome Jhon.
- `58d9990` — UI dashboard: maximizado, DPI-aware, anti-serrilhado e registro da sessão.
- `ceb2853` — senha única sem prazo, sem confirmação "OK" e registro do chat.
- `ffc61c6` — identidade por senha e preparo automático de PC novo.
- `b86bcf7` — remove "no seu PC" dos textos de onboarding, docstring e README.

## Registros de sessão

- [`docs/sessao-2026-12-07.md`](docs/sessao-2026-12-07.md) — PC de ajustes,
  UI nova (dashboard), correções de DPI/tela e pendências combinadas.
