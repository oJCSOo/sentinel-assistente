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

## Identidade antes de agir em PC novo

- Se o usuário disser "estou em um PC novo", "troquei de computador" ou equivalente,
  **não instale, não clone, não abra nada antes de confirmar a identidade**.
- Confirmação: `python scripts\verificar_identidade.py` (senha) → cria token de 15 min.
  Conferir depois com `python scripts\checar_identidade.py`.
- Só com `OK` do `checar_identidade.py` rode `scripts\pc_novo.ps1`.
- A senha fica guardada **apenas como hash PBKDF2** em `security/identidade.json`
  (repositório privado). Nunca gravar a senha em texto puro em arquivo, log ou commit.
- Para trocar a senha: `python scripts\definir_senha.py`.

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
