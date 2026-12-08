# Identidade

`identidade.json` guarda **somente um hash PBKDF2-HMAC-SHA256** (com salt e
iterações). A senha em texto puro nunca é gravada.

- Verificar (pede a senha): `python scripts\verificar_identidade.py`
- Checar se este PC já está liberado: `python scripts\checar_identidade.py`
- Trocar a senha: `python scripts\definir_senha.py`
- Revogar o acesso neste PC: `python scripts\bloquear_acesso.py`
- Definir a chave de dono: `python scripts\definir_chave_dono.py`

## Chave de dono (acesso total)

`dono.json` guarda só o hash da chave de dono (a mesma em qualquer PC, porque
vai no repositório privado). Digitando essa chave no chat, o Sentinel reconhece
o Jonatha como dono e passa a executar **sem pedir permissão**, ignorando os
bloqueios definidos no config. Para voltar às regras: digite `dono off`.

O modo dono não desliga os limites do próprio modelo de IA nem proteções do
Windows (ex.: processos críticos do sistema). O resto é você quem define.

## Como funciona

1. Você digita a senha uma vez. Se estiver certa, o PC fica liberado.
2. **O acesso não expira.** Não é preciso confirmar de novo depois.
3. O token `security/.verificado` guarda apenas `ok`, o nome do PC e a data.
   Ele não vai para o Git (cada PC tem o seu).
4. Trocar a senha ou rodar `bloquear_acesso.py` apaga o token.

O repositório precisa continuar **privado**. A senha é uma confirmação extra;
a proteção principal é o login do GitHub com 2FA.
