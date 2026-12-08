# Changelog

Todas as mudanças relevantes do Sentinel. Formato baseado em Keep a Changelog.

## [0.1.4-alpha.1] - 2026-12-07

### Identidade sem burocracia
- Basta digitar a senha uma vez: o PC fica liberado e **nao expira mais**.
- Removida a necessidade de confirmar "OK" no chat: o `pc_novo.ps1` pede a senha
  e segue sozinho quando ela confere.
- `scripts/bloquear_acesso.py`: revoga o acesso neste PC (para PC compartilhado).
- 6 testes novos cobrindo senha certa/errada, token permanente e revogacao.

## [0.1.3-alpha.1] - 2026-12-07

### Continuidade e seguranca
- Confirmacao de identidade por senha: guarda apenas hash PBKDF2-HMAC-SHA256
  (600 mil iteracoes + salt). A senha em texto puro nunca e gravada.
- Token de sessao de 15 minutos em `security/.verificado` (fora do Git).
- `scripts/pc_novo.ps1`: prepara um PC novo em 7 passos, e so depois da
  identidade confirmada (programas, GitHub, clone, dependencias, testes, abrir).
- `scripts/abrir_sentinel.ps1`: abre o Sentinel sem morrer junto com o terminal.
- `AGENTS.md` agora exige a confirmacao de identidade antes de agir em PC novo.

## [0.1.2-alpha.1] — 2026-12-07

### Interface
- Tema mais escuro e tecnológico: fundo quase preto, acento ciano neon,
  tipografia mono nos rótulos e linha de acento no topo.
- Removida a frase "Tudo roda no seu PC" de toda a interface.
- Subtítulo passou a "// sessão local"; borda do campo acende ao focar.
- Barra de título do Windows escura (DWM), combinando com o tema.
- Rolagem própria, fina e escura (substitui a barra branca nativa).
- Placeholder do campo só desaparece quando a pessoa começa a digitar.

## [0.1.1-alpha.1] — 2026-12-07

### Interface (prioridade máxima)
- Layout redesenhado: barra lateral com ações rápidas (Diagnóstico, Processos,
  Novidades, Meus apps, Limpar PC, Permissões, Auditoria, Ajuda).
- Cartão "Este PC" com medidores visuais de CPU e RAM.
- Cabeçalho novo com indicador online; conversa em blocos com rótulos.
- Campo de mensagem com placeholder e botão estilizado; dicas de teclado.
- Janela maior (1120x740) e centralizada.

### Alterado
- Versão para `0.1.1-alpha.1`.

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
