# SENTINEL

Assistente pessoal local para Windows, na bandeja do sistema, com
interface própria e ferramentas de sistema, busca na web e integração opcional com
modelos locais via Ollama.

**Versão:** `0.2.4-alpha.1` · **Interface oficial:** web (pywebview) em
`sentinel_app/ui/webapp.py`; Tkinter em `sentinel_app/ui/app.py` só como reserva.

## Como rodar

```bat
py -3 sentinel.py                 :: interface web (padrão)
py -3 sentinel.py --tk            :: interface Tkinter (reserva)
py -3 sentinel.py --minimizado    :: inicia escondido na bandeja
py -3 sentinel.py --version
py -3 sentinel.py --instalar      :: inicia com o Windows
py -3 sentinel.py --atalho        :: cria atalhos
```

Requisitos: Python 3.10+ e `py -3 -m pip install -r requirements.txt`
(inclui `pywebview`/WebView2).

## Estrutura

```
sentinel.py              ponto de entrada (compatível)
run.py                   atalho de execução
sentinel_app/
  bootstrap.py           argumentos, instância única, inicialização
  core/                  caminhos, config, permissões, auditoria, log, contexto local
  platform/windows.py    diagnóstico, processos, autostart, atalhos, ícone
  tools/web.py           busca web, imagens, notícias, leitura de páginas
  tools/registry.py      catálogo de ferramentas e permissões
  ai/ollama.py           integração com Ollama + captura de tela
  ai/provider.py         decisão de disponibilidade de IA
  game/catalog.py        apps conhecidos, dicas e API local do LoL
  ui/webapp.py           interface web (pywebview): Motor + Api + janela
  ui/web/                HTML/CSS/JS da interface e orbe 3D em canvas
  ui/app.py              interface Tkinter de reserva, bandeja e comandos
archive/ui_web_v3/       interface web antiga (arquivada, não usada)
tests/                   testes automatizados
```

## Dados do usuário

Ficam em `%USERPROFILE%\Sentinel` (fora do repositório):

- `config.json` — regras, permissões, bloqueios
- `perfil.json` — nome, uso de programas, buscas
- `auditoria.jsonl` — registro das ações executadas
- `agenda.json` — compromissos do contexto local
- `clima.json` — cache do clima (10 min)
- `relatorios/` — diagnósticos
- `cache/` — miniaturas
- `sentinel.log` — erros

## Sincronizar entre PCs (GitHub)

Repositório privado: `https://github.com/oJCSOo/sentinel-assistente`

### Primeira vez em um PC novo

```bat
git clone https://github.com/oJCSOo/sentinel-assistente Sentinel2
cd Sentinel2
powershell -ExecutionPolicy Bypass -File scripts\pc_novo.ps1
```

O script pede a **senha uma única vez**. Se estiver certa, ele segue sozinho:
instala Git e GitHub CLI se faltarem, conecta a conta, baixa/atualiza o projeto,
instala dependências, roda os testes e abre o Sentinel. Não é preciso confirmar
nada depois.

**O acesso não expira:** o PC fica liberado até você revogar
(`python scripts\bloquear_acesso.py`) ou trocar a senha
(`python scripts\definir_senha.py`).

A senha não fica salva: `security/identidade.json` guarda apenas o hash
PBKDF2-HMAC-SHA256. Nada é feito antes da senha conferir.

### Uso normal

```bat
python sentinel.py
```

Para enviar mudanças:

```bat
git add -A
git commit -m "descreva a mudanca"
git push
```

O agente lê `AGENTS.md` e `ESTADO.md` ao abrir a pasta do projeto.

Alternativa offline: `Sentinel_0.2.0-alpha.1_completo.zip` e
`Sentinel_historico.bundle` em `C:\Users\COORD\Documents\Sentinel_para_levar`.

## Comandos principais

`ajuda`, `diagnostico`, `processos`, `erros`, `inicio`, `apps`, `pesquisar <termo>`,
`imagens <termo>`, `noticias`, `ler <n>`, `resumir <n>`, `abrir <site/programa>`,
`fechar <pid/nome>`, `executar <comando>`, `permissao`, `auditoria`, `sobre`, `ia`.

Contexto local: `clima`, `agenda`, `agendar 15:30 dentista`,
`desmarcar <número|texto>`, `cidade <nome>`, `meu dia`.

## Permissões

Cada ação tem nível `sempre`, `perguntar` ou `nunca` (`permissao <acao> <nivel>`).
Ações destrutivas passam pelo motor de permissões e são registradas na auditoria.

## Provedores de IA (Alpha 2.0)

O Sentinel pode conversar pelo Ollama local ou por APIs compatíveis com Chat Completions:
OpenAI, OpenRouter, Google Gemini, DeepSeek, Groq e endpoint personalizado.

Selecione no chat:

```text
provedor ollama
provedor openai
provedor openrouter
provedor gemini
provedor deepseek
provedor groq
modo normal
modo tecnico
ia
```

Para provedores de nuvem, defina a chave como variável de ambiente do Windows e reinicie o Sentinel. Exemplo no PowerShell (não cole sua chave no chat nem no Git):

```powershell
setx OPENAI_API_KEY "SUA_CHAVE"
```

Variáveis aceitas: `OPENAI_API_KEY`, `OPENROUTER_API_KEY`, `GEMINI_API_KEY`,
`DEEPSEEK_API_KEY`, `GROQ_API_KEY`. O endpoint personalizado usa
`SENTINEL_API_KEY`; configure também `ia.provedores.custom.base_url` e
`ia.provedores.custom.modelo` no `%USERPROFILE%\\Sentinel\\config.json`.

As chaves não são gravadas no `config.json`. O Sentinel não presume que um provedor
seja gratuito: preço, limites e disponibilidade dependem da conta e do serviço.
O Ollama continua sendo a opção local e padrão. Imagens/visão e ferramentas com
chamadas estruturadas ainda usam o caminho local legado nesta etapa.

Use `resposta técnica: <pergunta>` para detalhar uma única resposta, ou
`modo tecnico` para manter o modo técnico até voltar a `modo normal`.

## IA local (opcional)

O Sentinel funciona sem IA. Para usar o Ollama:

```bat
ollama pull qwen2.5:3b
ollama pull qwen2.5vl:3b
```

O modelo configurado precisa estar instalado; se não estiver, o Sentinel avisa em
vez de dar erro.

## Testes

```bat
py -3 -m unittest discover -s tests -v
```

## Build do executável

```bat
build_exe.bat
```

Gera `dist\Sentinel\Sentinel.exe`.

No executável, a pasta `security\` fica **ao lado do `Sentinel.exe`** (hashes da
senha/chave e o token permanente). Ela é criada no primeiro uso a partir dos
hashes empacotados; o token nunca vai dentro do build. Não apague essa pasta.

## Estado do roadmap

- **Alpha 0.1** — fundação consolidada: pacote modular, auditoria,
  registro de ferramentas, testes, correções críticas.
- **Alpha 2.0 (em andamento)** — interface web com orbe 3D, contexto local
  (clima/agenda/“meu dia”) e, em seguida, abstração multi-provedor de IA
  (Ollama + nuvem opcional).
