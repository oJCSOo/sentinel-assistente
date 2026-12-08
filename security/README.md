# Identidade

`identidade.json` guarda **somente um hash PBKDF2-HMAC-SHA256** (com salt e
iterações). A senha em texto puro nunca é gravada.

- Verificar (pede a senha): `python scripts\verificar_identidade.py`
- Checar se este PC já está liberado: `python scripts\checar_identidade.py`
- Trocar a senha: `python scripts\definir_senha.py`
- Revogar o acesso neste PC: `python scripts\bloquear_acesso.py`

## Como funciona

1. Você digita a senha uma vez. Se estiver certa, o PC fica liberado.
2. **O acesso não expira.** Não é preciso confirmar de novo depois.
3. O token `security/.verificado` guarda apenas `ok`, o nome do PC e a data.
   Ele não vai para o Git (cada PC tem o seu).
4. Trocar a senha ou rodar `bloquear_acesso.py` apaga o token.

O repositório precisa continuar **privado**. A senha é uma confirmação extra;
a proteção principal é o login do GitHub com 2FA.
