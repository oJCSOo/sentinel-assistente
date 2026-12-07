# Changelog

Todas as mudanças relevantes do Sentinel. Formato baseado em Keep a Changelog.

## [0.1.0-alpha.1] — 2026-12-07

### Adicionado
- Estrutura em pacote `sentinel_app/` com camadas `core`, `platform`, `tools`, `ai`,
  `game` e `ui`, preservando o histórico via `git mv`.
- Auditoria estruturada em `auditoria.jsonl` e comando `auditoria`.
- Catálogo de ferramentas (`tools/registry.py`) e abstração de disponibilidade de IA
  (`ai/provider.py`).
- 13 testes automatizados (`tests/`), README, CHANGELOG e `.gitignore`.
- Launcher `run.py` e opção `--version`.

### Corrigido
- Comando desconhecido não gera mais erro quando o Ollama está ativo mas o modelo
  configurado não está instalado; agora há mensagem orientando `ollama pull`.
- `fechar` não encerra mais o processo errado quando o nome é ambíguo.
- Versão unificada em `0.1.0-alpha.1`.

### Alterado
- Configuração ganhou `schema_version` e passa a remover chaves obsoletas da v1
  (`pode_navegar`, `sites_bloqueados`, `programas_permitidos`, etc.).
- Interface web 3.0 movida para `archive/ui_web_v3/` (não integrada).

## [0.0.1-baseline] — 2026-12-07
- Estado original encontrado: Sentinel 2.0 beta (Tkinter funcional + módulos web
  órfãos). Ponto de recuperação no Git.
