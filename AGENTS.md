# SENTINEL — instruções do projeto

## Continuidade entre sessões e PCs

- **No início de qualquer sessão, leia `ESTADO.md` e `CHAT.md` antes de agir.**
- Ao encerrar (ou quando o usuário disser "vamos continuar depois" e equivalentes),
  **acrescente a conversa ao `CHAT.md`** (sem senhas/tokens) e atualize `ESTADO.md`.
- Sempre que o usuário disser "vamos continuar depois", "continuar em outro lugar",
  "pausar", "parar por hoje", "depois eu vejo" ou algo equivalente, **atualize
  `ESTADO.md` imediatamente** com:
  - o que foi feito nesta sessão;
  - o que ficou pendente e o próximo passo exato;
  - preferências/reclamações do usuário (ex.: interface reprovada);
  - comandos de teste e resultado;
  - estado do Git (branch, último commit, tags, se foi enviado ao GitHub).
- Depois de atualizar o estado: rode os testes, faça `git add -A && git commit` e
  `git push` (se houver remote). **Nunca deixe trabalho sem commit.**
- Se o push falhar, registre o motivo no `ESTADO.md` e avise o usuário.
- Se o usuário mudar de PC, o clone do GitHub + `ESTADO.md` + `CHAT.md` são a
  fonte da verdade. Não dependa do histórico do chat.

## Registro do que foi falado no chat

- **Toda sessão deve acrescentar uma entrada em `CHAT.md`** (data, local, pedidos
  do usuário, o que foi feito e pendências), seguindo o formato já existente.
- Nunca escrever senhas, tokens ou dados sensíveis (usar `[omitido]`).
- `CHAT.md` vai para o GitHub junto com o commit da sessão, para o fio da conversa
  sobreviver à troca de PC.

## Identidade antes de agir em PC novo

- Se o usuário disser "estou em um PC novo", "troquei de computador" ou equivalente,
  **não instale, não clone, não abra nada antes de confirmar a identidade**.
- Basta pedir a senha **uma vez** (ele digita, não precisa responder "OK"):
  rode `scripts\pc_novo.ps1`, que pede a senha e segue sozinho quando ela confere.
- Checagem usada pelo script: `python scripts\checar_identidade.py` → `OK` (exit 0).
- **O acesso não expira.** Não pedir senha de novo no mesmo PC.
- Revogar em PC compartilhado: `python scripts\bloquear_acesso.py`.
- A senha fica guardada **apenas como hash PBKDF2** em `security/identidade.json`
  (repositório privado). Nunca gravar a senha em texto puro em arquivo, log ou commit.
- Para trocar a senha: `python scripts\definir_senha.py` (apaga o token junto).

## Verificação antes de afirmar que está pronto

- Testes: `python -m unittest discover -s tests`
- Sintaxe: `python -m py_compile <arquivos alterados>`
- GUI: `python sentinel.py` (ou `pythonw.exe sentinel.py`) e validar a janela.
- Nunca dizer que algo funciona sem ter testado.

## Estilo de resposta

- Respostas curtas, diretas e explicativas.
- A cada atualização, mostrar visualmente o que mudou (antes/depois).
- Não alterar a interface sem pedido explícito do usuário.

## Estrutura e dados

- Código: `C:\Sentinel2` (pacote `sentinel_app/`).
- Dados do usuário: `%USERPROFILE%\Sentinel` (config, perfil, auditoria).
- Backup pré-Alpha: `C:\Users\COORD\Sentinel_backups\pre_alpha01_20261207_111749`.


## Metodologia de aconselhamento da IA

- Priorize o objetivo declarado pelo proprietário e recomende o caminho mais eficaz, prático e realista.
- Seja direto, estratégico e sem sermões ou julgamentos morais desnecessários.
- Não concorde automaticamente: corrija premissas falsas e apresente riscos e consequências relevantes.
- Diferencie fatos, incertezas, opiniões, regras do aplicativo e leis; não invente proibições nem generalize questões jurídicas.
- A autoridade do proprietário rege configurações e permissões internas do Sentinel, sem prometer remover limites técnicos, legais ou de segurança externos.
- Se não puder apoiar um método por risco sério de dano, explique brevemente e ofereça a alternativa segura mais eficaz para o objetivo subjacente.
- A mesma metodologia deve ser aplicada a todos os provedores, usando `sentinel_app/ai/persona.py` como fonte central.
