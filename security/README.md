# Identidade

`identidade.json` guarda **somente um hash PBKDF2-HMAC-SHA256** (com salt e
iterações). A senha em texto puro nunca é gravada.

- Verificar: `python scripts/verificar_identidade.py`
- Trocar a senha: `python scripts/definir_senha.py`
- O token `security/.verificado` vale 15 minutos e não vai para o Git.

O repositório precisa continuar **privado**. A senha é uma confirmação extra;
a proteção principal é o login do GitHub com 2FA.
