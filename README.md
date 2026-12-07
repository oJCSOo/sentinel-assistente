# SENTINEL

Assistente pessoal local para Windows, na bandeja do sistema, com
interface própria e ferramentas de sistema, busca na web e integração opcional com
modelos locais via Ollama.

**Versão:** `0.1.2-alpha.1` · **Interface oficial:** Tkinter (`sentinel_app/ui/app.py`)

## Como rodar

```bat
python sentinel.py
python sentinel.py --minimizado   :: inicia escondido na bandeja
python sentinel.py --version
python sentinel.py --instalar     :: inicia com o Windows
python sentinel.py --atalho       :: cria atalhos
```

Requisitos: Python 3.10+ e `pip install -r requirements.txt`.

## Estrutura

```
sentinel.py              ponto de entrada (compatível)
run.py                   atalho de execução
sentinel_app/
  bootstrap.py           argumentos, instância única, inicialização
  core/                  caminhos, config, permissões, auditoria, log
  platform/windows.py    diagnóstico, processos, autostart, atalhos, ícone
  tools/web.py           busca web, imagens, notícias, leitura de páginas
  tools/registry.py      catálogo de ferramentas e permissões
  ai/ollama.py           integração com Ollama + captura de tela
  ai/provider.py         decisão de disponibilidade de IA
  game/catalog.py        apps conhecidos, dicas e API local do LoL
  ui/app.py              interface Tkinter, bandeja e laço de comandos
archive/ui_web_v3/       interface web antiga (arquivada, não usada)
tests/                   testes automatizados
```

## Dados do usuário

Ficam em `%USERPROFILE%\Sentinel` (fora do repositório):

- `config.json` — regras, permissões, bloqueios
- `perfil.json` — nome, uso de programas, buscas
- `auditoria.jsonl` — registro das ações executadas
- `relatorios/` — diagnósticos
- `cache/` — miniaturas
- `sentinel.log` — erros

## Sincronizar entre PCs (GitHub)

Repositório privado: `https://github.com/oJCSOo/sentinel-assistente`

### Primeira vez em um PC novo

Confirme a identidade e deixe o script preparar tudo:

```bat
git clone https://github.com/oJCSOo/sentinel-assistente Sentinel2
cd Sentinel2
python scripts\verificar_identidade.py
powershell -ExecutionPolicy Bypass -File scripts\pc_novo.ps1
```

O `pc_novo.ps1` instala Git e GitHub CLI se faltarem, conecta a conta,
baixa/atualiza o projeto, instala dependências, roda os testes e abre o Sentinel.
**Nada é feito antes da senha de identidade ser confirmada.**

A senha não fica salva: `security/identidade.json` guarda apenas o hash
PBKDF2-HMAC-SHA256. Para trocar: `python scripts\definir_senha.py`.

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

Alternativa offline: `Sentinel_0.1.3-alpha.1_completo.zip` e
`Sentinel_historico.bundle` em `C:\Users\COORD\Documents\Sentinel_para_levar`.

## Comandos principais

`ajuda`, `diagnostico`, `processos`, `erros`, `inicio`, `apps`, `pesquisar <termo>`,
`imagens <termo>`, `noticias`, `ler <n>`, `resumir <n>`, `abrir <site/programa>`,
`fechar <pid/nome>`, `executar <comando>`, `permissao`, `auditoria`, `sobre`, `ia`.

## Permissões

Cada ação tem nível `sempre`, `perguntar` ou `nunca` (`permissao <acao> <nivel>`).
Ações destrutivas passam pelo motor de permissões e são registradas na auditoria.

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
python -m unittest discover -s tests -v
```

## Build do executável

```bat
build_exe.bat
```

Gera `dist\Sentinel\Sentinel.exe`.

## Estado do roadmap

- **Alpha 0.1** — fundação consolidada (este estado): pacote modular, auditoria,
  registro de ferramentas, testes, correções críticas.
- Próximo: **Alpha 0.2** — abstração multi-provedor de IA (Ollama + nuvem opcional)
  e memória/contexto próprio.
