# Changelog

## Atualização de metodologia — 2026-12-09
- Personalidade centralizada em `sentinel_app/ai/persona.py` e compartilhada pelos provedores local (Ollama) e em nuvem.
- O Sentinel agora prioriza os objetivos do proprietário, recomenda caminhos eficazes e evita sermões/julgamentos desnecessários; mantém precisão factual, distingue lei de opinião e explica riscos sem generalizações.
- Mantidos limites contra facilitação de abuso de menores, violência, fraude, invasão, roubo de credenciais e dano deliberado. Autoridade administrativa do dono não é apresentada como poder de remover limites externos ao aplicativo.
- Adicionados testes automatizados para a metodologia e suas salvaguardas.


## [0.2.4-alpha.1] - 2026-12-09

### Alpha 2.4 — evolução final da primeira etapa
- Nova experiência visual do Sentinel: hierarquia mais limpa, textos amigáveis, chat em cartões legíveis, compositor arredondado, painel administrativo em gaveta responsiva e ajustes para telas menores.
- Streaming de Ollama e provedores compatíveis agora lê eventos SSE com chunk_size=1 para reduzir buffering e exibir os primeiros fragmentos assim que chegam.
- Autodesenvolvimento agora roda em tarefa de segundo plano, com status consultável e progresso visível na interface; a UI não fica bloqueada esperando a chamada longa.
- Contexto de código passou a ser selecionado por relevância de caminhos/nomes e arquivos centrais, em vez de enviar os primeiros arquivos encontrados aleatoriamente.
- Limites do plano ajustados para até 8 arquivos; geração local/nuvem tem teto de saída menor para reduzir latência e propostas excessivamente grandes.
- Novo otimizador administrativo: lista apenas processos de aplicativos opcionais conhecidos (Discord, Spotify, Steam, Epic Games Launcher, Battle.net, Teams, WhatsApp e Telegram).
- Pode encerrar aplicativos individualmente ou em lote após confirmação explícita; usa terminate/wait normal, nunca força kill e não toca em processos/serviços críticos do Windows.
- Novos testes cobrem allowlist, bloqueio de processos protegidos, verificação de identidade do processo e encerramento gracioso.
- Versão atualizada para 0.2.4-alpha.1.

### Complemento 2026-12-10 — modo dono e validação no Windows
- A mensagem de ativação do modo dono agora lista capacidades e limites e ensina `dono off`.
- A chave do dono é mascarada no chat (`••••••`) e na auditoria (`chave de administrador`); registros antigos com a chave em texto puro foram saneados no arquivo local.
- A bolha da mensagem do usuário passou a ser criada por evento do Python, garantindo que a chave nunca seja exibida antes do mascaramento.
- Novos testes de ponte web cobrem o mascaramento e a mensagem de capacidades; total: 59 testes.
- Correção da persona para conter explicitamente "não invente fatos" e "não invente proibições"; o commit anterior dizia ter corrigido, mas estava vazio e o teste falhava.
- UI 0.2.4 e painel ADMIN validados no Windows; streaming com o modelo 3b ficou inconclusivo e será repetido com a máquina livre.

### Limites honestos
- Streaming mais rápido melhora a chegada dos fragmentos na tela, não a velocidade de inferência do modelo.
- O autodesenvolvimento ainda depende da velocidade/capacidade do provedor escolhido; modelos locais pequenos podem continuar lentos ou produzir código limitado.
- Otimização não faz overclock, não desativa serviços, não mexe no registro, não encerra navegadores ou programas fora da allowlist.
- Nenhum processo é encerrado silenciosamente. A seleção e confirmação do proprietário são obrigatórias.
- Teste visual e operacional no Windows permanece pendente até o usuário atualizar a branch.


## [0.2.3-alpha.1] - 2026-12-09

### Alpha 2.3 — Centro de Comando
- Painel administrativo ganhou monitoramento local de CPU, RAM, armazenamento, tempo ligado, informações do sistema e bateria quando disponível.
- Diagnóstico identifica pressão elevada de CPU, RAM, disco e memória virtual com alertas objetivos.
- Exibe os cinco processos com maior consumo de RAM sem coletar linha de comando, arquivos pessoais ou conteúdo dos processos.
- Relatórios JSON podem ser salvos localmente em `~/Sentinel/relatorios`; nenhuma métrica é enviada à internet.
- Novas rotas da ponte pywebview são exclusivas do modo administrador e registram auditoria.
- Criados testes para coleta, alertas e exportação de relatórios.
- Preservada a Alpha 2.1 e o fluxo de autodesenvolvimento; versão atualizada para 0.2.3-alpha.1.

### Limites
- Métricas são fotografias do momento da coleta; não substituem monitoramento contínuo nem diagnóstico de hardware especializado.
- GPU dedicada não é identificada nesta etapa; não instalar drivers nem executar comandos de sistema automaticamente.
- Não há acesso remoto, controle de processos ou encerramento automático de aplicativos.


## [0.2.1-alpha.1] - 2026-12-09

### Alpha 2.1 — autodesenvolvimento controlado
- Adicionado motor que fornece ao modelo contexto do próprio código e recebe propostas estruturadas para criar ou alterar até 12 arquivos por solicitação.
- Painel administrativo ganhou console de desenvolvimento: descrever pedido, revisar diffs e aprovar a aplicação explicitamente.
- Alterações aprovadas recebem backup fora do repositório; arquivos são gravados atomicamente e erros de sintaxe detectados provocam reversão automática.
- Caminhos absolutos, traversal, extensões não permitidas, pastas de dependências e arquivos de credenciais são bloqueados.
- O agente não executa comandos arbitrários gerados pelo modelo. Execução de testes e integração de ferramentas adicionais permanecem etapas futuras.
- Contexto ampliado do Ollama é solicitado apenas durante autodesenvolvimento; o restante das conversas mantém o limite padrão.
- Fundo ganhou movimento ambiente lento; orbe recebeu maior densidade de amostragem e antialiasing.
- A interface consulta eventos mais rapidamente durante streaming e reduz a frequência quando está ociosa.

### Limitações conhecidas
- A qualidade e a capacidade de gerar código dependem do modelo selecionado e do seu limite de contexto; isso não torna o Sentinel mais inteligente que o modelo que o alimenta.
- O fluxo de autodesenvolvimento ainda é uma primeira versão: não faz pesquisa web autônoma, não instala dependências, não executa comandos livres, não cria PRs sozinho e não reinicia o programa após mudanças.
- Teste visual no Windows ainda necessário.


## [0.2.0-alpha.2] - 2026-12-09

### Alpha 2.0 — primeira etapa: provedores de IA
- Adicionado adaptador de streaming para OpenAI, OpenRouter, Gemini, DeepSeek,
  Groq e endpoints compatíveis com Chat Completions.
- Ollama permanece como provedor padrão; seleção pelo comando `provedor <nome>`.
- Chaves de API lidas de variáveis de ambiente, sem persistir segredos no config.
- Adicionados modo de resposta técnico persistente e prefixo técnico por pergunta.
- Diagnóstico `ia` e endpoint da interface mostram o provedor selecionado.
- Configuração migrada para schema v6.

### Interface administrativa
- Painel administrativo com animação radial iniciada no centro da orbe e paleta experimental verde/vermelha.
- Seletor visual de provedor, mantendo as chaves fora do arquivo de configuração.
- Leitor de código-fonte somente leitura, restrito a arquivos permitidos e ao modo administrador.
- Corrigido: ativar o modo dono não substitui o nome já salvo no perfil.

### Limitações desta etapa
- Visão/captura de tela e chamadas de ferramentas ainda usam o caminho Ollama legado.
- Não há fallback automático nem cadastro de chaves na interface; as chaves seguem em variáveis de ambiente.
- Atualização automática e gerenciamento multi-máquina ainda não foram implementados.
- GitHub Actions aprovou os testes unitários anteriores; esta rodada acrescenta verificações de sintaxe Python e JavaScript.



Todas as mudanças relevantes do Sentinel. Formato baseado em Keep a Changelog.

## [0.2.0-alpha.1] - 2026-12-09

### Interface web (pywebview)
- A interface padrão agora é **web** (pywebview + WebView2), com HTML/CSS/JS
  local e sem CDN. O Tkinter continua como reserva: `py -3 sentinel.py --tk`.
- Tela inicial limpa: orbe **3D em canvas** (esfera wireframe, polos fechados,
  anéis orbitais, poeira e brilho) e a frase do seu dia.
- O chat fica **escondido** até você digitar ou clicar; ao enviar, ele expande em
  tela cheia e a resposta aparece em streaming. `Esc` volta ao orbe.
- Splash de identidade em JS: senha uma vez, sem “OK”; PC já liberado entra
  direto. Nome e chave de dono aparecem no topo.
- Janela sem borda, ocupando a área útil da tela, com minimizar/fechar próprios.
- No executável, a ponte JS↔Python não tenta mais inspecionar o motor nem a
  janela (isso travava a inicialização no Windows). A pasta `security/` fica ao
  lado do `.exe`; os hashes vêm do pacote e o token `.verificado` nunca é
  empacotado.

### Contexto local
- Novo `sentinel_app/core/contexto.py`: clima por `wttr.in` (cache de 10 min,
  cidade automática ou definida), agenda em `%USERPROFILE%\Sentinel\agenda.json`
  e resumo do dia com alertas de disco/RAM.
- Comandos: `clima`, `agenda`, `agendar 15:30 dentista`, `agendar 10/12 09:00 reunião`,
  `desmarcar <número|texto>`, `cidade <nome>` e `meu dia` / `resumo do dia`.
- Leitura de datas à mão para funcionar também no Python 3.15 (o `strptime`
  passou a recusar `%d` sem ano).
- Config `schema_version: 5` com a chave `cidade` (vazia = descobre sozinho).

### Qualidade
- 34 testes passando (contexto, agenda, resumo sem internet e migração v5).
- Teste real da UI web: orbe idle, “meu dia” em tela cheia, “hora” instantâneo,
  volta ao orbe e login com identidade temporária (senha errada e certa).

## [0.1.7-alpha.1] - 2026-12-08

### Memória que fica
- O Sentinel agora **lembra das conversas entre sessões**: cada troca é guardada
  em `%USERPROFILE%\Sentinel\memoria.jsonl`, só neste PC.
- Ao abrir, ele retoma as últimas falas; ao perguntar, busca trechos antigos
  relacionados (por palavra) e usa como contexto.
- "esquecer tudo" apaga a memória (com confirmação); "limpar" limpa só a tela.
- Testes cobrindo gravar/retomar, busca de lembrança e apagar.

### Modo dono (chave ADM)
- Chave de dono (maiúsculas e minúsculas valem o mesmo) ativa o **acesso total**:
  o Sentinel reconhece o Jonatha como dono, executa sem pedir permissão
  (tudo vira "sempre") e ignora os bloqueios do config.
- A chave não fica em texto: `security/dono.json` guarda só hash PBKDF2
  (600 mil iterações + salt), e vale em qualquer PC com o repositório.
- No chat a chave aparece mascarada e a auditoria registra apenas
  "chave de administrador" (nunca o texto).
- `dono off` volta às regras normais. O modo dono fica gravado no PC.
- `scripts/definir_chave_dono.py` troca a chave.
- Limites que continuam: o próprio modelo de IA e processos críticos do Windows.
- 31 testes (4 de dono + 3 de memória persistente + 3 de memória da sessão).

## [0.1.6-alpha.1] - 2026-12-08

### Inteligência e memória
- O Sentinel agora **lembra da conversa** (últimas trocas): dá para perguntar
  "qual é o meu nome?" depois de se apresentar. Memória só na sessão, nada em
  disco; some ao fechar ou ao digitar `limpar`.
- Prompt do sistema reescrito: responde como conversa de verdade, pode explicar
  e comparar, e é instruído a não inventar fatos.
- Modelo padrão voltou ao `qwen2.5:3b` (mais coerente que o 1.5b); como a
  resposta é em streaming, o primeiro pedaço chega em ~0,5 s e o texto cresce
  na tela. `qwen2.5:1.5b` continua disponível em `modelo texto qwen2.5:1.5b`.
- Perguntas comuns não são mais desviadas para comandos: só verbos explícitos
  ("abrir", "pesquisar", "notícias", "dicas") acionam atalhos; o resto vai para
  a IA. Diagnóstico deixou de disparar só por conter "meu pc" ou "status".
- Migração de config `schema_version: 4`.
- 24 testes (3 novos de memória da conversa).

### Visual neon
- Paleta nova: fundo azul-marinho quase preto, orbe com anel ciano e brilho,
  waveform de 7 barras, cards escuros com borda ciano.
- Texto sob o orbe: "PRONTO / Pergunte ou digite um comando".

## [0.1.5-alpha.1] - 2026-12-08

### Splash de identidade
- A janela abre mostrando **só o orbe animado** em fundo preto (anel, halo e
  "SENTINEL"), com campo de senha logo abaixo.
- Senha certa: anel verde nasce no orbe, cresce e revela o dashboard.
- Senha errada: o estado fica vermelho ("senha incorreta") e volta ao normal.
- Se o PC já foi liberado antes, o splash **não aparece** (entra direto).

### Resposta da IA mais rápida
- Respostas agora aparecem **em tempo real** (streaming), pedaço por pedaço,
  em vez de esperar tudo para mostrar.
- Modelo padrão passou de `qwen2.5:3b` para `qwen2.5:1.5b`: ~15 tokens/s em vez
  de ~8 neste PC (i3-10300, 8 GB, sem GPU).
- Modelo **pré-carregado** na abertura (segundo plano) e `keep_alive` de 30 min:
  acaba o atraso de ~7 s para carregar do disco na primeira pergunta.
- `num_ctx` fixo em 2048 e `num_predict` menor para respostas curtas.
- Atalhos naturais sem IA (hora, data, abrir programa, pesquisar, notícias,
  dicas, diagnóstico, limpar temporários), instantâneos e sem erro de
  classificação.
- Migração de config `schema_version: 3` troca o modelo lento pelo rápido
  (respeita quem escolheu outro modelo de propósito).
- 21 testes (2 novos de migração de modelo).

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
