# ESTADO ATUAL — SENTINEL

**Atualizado:** 2026-12-09 (Alpha 2.0 — painel admin e provedores em implementação)
**Versão:** `0.2.0-alpha.2` (prévia em branch; não integrada à master)
**Branch:** `alpha-2/multi-provider` (base `master`)
**Tags:** `v0.0.1-baseline`, `v0.1.0-alpha.1`, `v0.1.2-alpha.1`, `v0.1.3-alpha.1`, `v0.1.4-alpha.1`, `v0.1.5-alpha.1`, `v0.1.6-alpha.1`, `v0.1.7-alpha.1`, `v0.2.0-alpha.1`
**GitHub:** [oJCSOo/sentinel-assistente](https://github.com/oJCSOo/sentinel-assistente) (privado) — `origin`, branch `master`, tags enviadas.
**Base estável:** `master` · commit `2201acc` (Alpha 0.2.0-alpha.1).
**Trabalho Alpha 2.0:** branch `alpha-2/multi-provider`; multi-provedor, modo técnico, painel admin web, seletor visual de provedor e leitor de código-fonte somente leitura. PR #1 aberto para revisão: https://github.com/oJCSOo/sentinel-assistente/pull/1.
**Executável:** `C:\SentinelApp\Sentinel.exe` 0.2.0-alpha.1, testado nesta máquina em 09/12.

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
  em `security/dono.json`; `dono off` volta às regras. Chave mascarada no chat e
  na auditoria.
- **UI nova web** (`sentinel_app/ui/webapp.py` + `web/`): janela sem borda em
  pywebview/WebView2, orbe 3D em canvas, chat escondido que expande em tela cheia,
  streaming, splash de identidade e nome no topo. Tkinter só como reserva
  (`py -3 sentinel.py --tk`).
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
- **34 testes automatizados** passando (25 do núcleo + 3 de contexto + 6 de identidade).
- IA local: `qwen2.5:3b` de texto (padrão) e `qwen2.5:1.5b` para respostas mais rápidas.
- Registros: [`CHAT.md`](CHAT.md), [`docs/sessao-2026-12-07.md`](docs/sessao-2026-12-07.md).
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

- **Alpha 2.0 em andamento (branch `alpha-2/multi-provider`)**: camada de nuvem para
  OpenAI, OpenRouter, Gemini, DeepSeek, Groq e endpoint compatível; Ollama segue
  padrão. Comandos `provedor <nome>`, `modo tecnico|normal` e prefixo
  `resposta técnica:`. Chaves lidas por variáveis de ambiente, não gravadas no
  config. CI do GitHub Actions: 39 testes aprovados (Python 3.12).
  Limitações: visão e chamadas de ferramentas seguem no Ollama; sem fallback automático. O seletor visual troca o provedor, mas as chaves continuam em variáveis de ambiente. O leitor de código é somente leitura; atualização automática e gerenciamento multi-máquina ainda não foram implementados. Voz fica para depois.
- Implementado nesta rodada (aguardando teste visual no Windows): painel de administrador com expansão radial a partir do centro da orbe, paleta experimental verde/vermelha, seletor visual de provedor e leitor de código-fonte somente leitura com lista permitida. Ativar o modo dono não sobrescreve o nome salvo no perfil.
- Próximas prioridades do Alpha 2.0: validar a UI no Windows; cadastrar credenciais com armazenamento seguro; fallback controlado; pesquisa web com fontes; atualização do app com prévia/diff/testes/aprovação/rollback; memória factual de contatos; agente por PC, pareamento criptografado e painel da máquina-mestre.
- Multi-máquina: arquitetura pretendida com um agente por PC, dispositivo mestre,
  pareamento autenticado, canal criptografado, revogação e auditoria; sem acesso
  remoto invisível ou irrestrito por padrão.
- Memória de pessoas: guardar fatos objetivos com origem e contexto; não inferir
  atributos sensíveis de terceiros (por exemplo, orientação sexual).
- Identidade: nome salvo no perfil e autenticação por senha/hash não equivalem a
  reconhecimento facial ou de voz. Voz permanece adiada por falta de microfone.
- Contexto local evoluir: previsão de vários dias, lembretes do dia e notícias
  da cidade (sem inventar integrações).
- Modelo de visão (`qwen2.5vl:3b`) ainda não instalado — só o de texto.
- Refinar o visual: brilho dos cards, ícones vetoriais e logo maior.
- Trocar a senha de identidade por uma frase longa (a atual é curta).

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
