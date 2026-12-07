# Interface web 3.0 (arquivada)

Estes arquivos (`dia.py`, `painel.py`, `interface.py`) foram **arquivados** na
Alpha 0.1.

Motivo: formavam uma segunda interface (servidor HTTP local + HTML) que nunca foi
ligada ao aplicativo. O `painel.py` dependia de `app.entrada_web()` e de comandos
(`resumo`, `melhorias`) que não existiam. A interface oficial da Alpha 0.1 é a
Tkinter, em `sentinel_app/ui/app.py`.

O código foi preservado integralmente para uma fase futura de integração. Os
imports apontam para os módulos antigos (`sistema`, `busca`, `nucleo`) e não
funcionam como estão; ao retomar, adapte para `sentinel_app.*`.
