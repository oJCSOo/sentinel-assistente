/* Interface do Sentinel: orbe 3D, chat escondido e expansão em tela cheia. */
(function () {
  "use strict";

  const $ = (s) => document.querySelector(s);
  const body = document.body;

  let orb = null;
  let orbSplash = null;
  let estado = "orbe";          // orbe | composer | conversa
  let pensando = false;
  let bolhaStream = null;
  let timerVoltar = null;
  let timerCtx = null;
  let dados = { nome: "", dono: false, versao: "", modelo: "" };
  let pronto = false;
  let tentando = false;
  let planoAutodesenvolvimento = null;

  // ------------------------------------------------------------- utilidades
  // a ponte do pywebview pode demorar (ou engasgar) na primeira chamada
  function comPrazo(promessa, ms) {
    return Promise.race([
      promessa,
      new Promise((_, rejeitar) => setTimeout(() => rejeitar(new Error("tempo")), ms)),
    ]);
  }
  function agora() {
    const d = new Date();
    return String(d.getHours()).padStart(2, "0") + ":" + String(d.getMinutes()).padStart(2, "0");
  }

  function rolar(force) {
    const th = $("#thread");
    const perto = th.scrollHeight - th.scrollTop - th.clientHeight < 160;
    if (force || perto) th.scrollTop = th.scrollHeight;
  }

  function cancelarVolta() {
    if (timerVoltar) { clearTimeout(timerVoltar); timerVoltar = null; }
  }

  function agendarVolta(ms) {
    cancelarVolta();
    timerVoltar = setTimeout(() => {
      if (pensando) return;
      if ($("#txt").value.trim()) return;
      voltarOrbe();
    }, ms || 20000);
  }

  function toast(txt) {
    const t = $("#toast");
    t.textContent = txt;
    t.classList.add("on");
    clearTimeout(t._t);
    t._t = setTimeout(() => t.classList.remove("on"), 2600);
  }

  function definirAdmin(ativo) {
    body.dataset.admin = ativo ? "true" : "false";
    const tag = $("#donoTag");
    if (tag) {
      tag.classList.toggle("hidden", !ativo);
      tag.textContent = ativo ? "PAINEL ADMIN" : "DONO";
    }
    if (!ativo) {
      $("#adminPanel").classList.add("hidden");
      planoAutodesenvolvimento = null;
      $("#selfDevApply").classList.add("hidden");
      $("#selfDevPreview").classList.add("hidden");
    }
  }

  function abrirPainelAdmin() {
    if (body.dataset.admin !== "true") return;
    $("#adminPanel").classList.remove("hidden");
    carregarProvedor();
    atualizarDiagnostico();
  }

  async function carregarProvedor() {
    if (body.dataset.admin !== "true") return;
    try {
      const r = await comPrazo(pywebview.api.ia(), 6000);
      if (r && r.provedor) $("#providerSelect").value = r.provedor;
      $("#providerStatus").textContent = r && r.ok
        ? "Conectável · " + (r.modelo || r.provedor)
        : "Não configurado ou indisponível: " + ((r && (r.erro || r.motivo)) || "verifique o provedor");
    } catch (e) {
      $("#providerStatus").textContent = "Não foi possível consultar o provedor.";
    }
  }

  async function aplicarProvedor() {
    const nome = $("#providerSelect").value;
    $("#providerStatus").textContent = "Aplicando…";
    try {
      const r = await comPrazo(pywebview.api.selecionar_provedor(nome), 6000);
      if (!r || !r.ok) throw new Error((r && r.erro) || "Falha ao selecionar.");
      toast("Provedor selecionado: " + nome + ". Reinicie a conversa para usar a nova configuração.");
      await carregarProvedor();
    } catch (e) {
      $("#providerStatus").textContent = e.message;
    }
  }

  async function carregarCodigo() {
    if (body.dataset.admin !== "true") return;
    const caminho = $("#sourceSelect").value;
    $("#sourceText").textContent = "Carregando…";
    $("#sourceViewer").classList.remove("hidden");
    try {
      const r = await comPrazo(pywebview.api.codigo_fonte(caminho), 8000);
      if (!r || !r.ok) throw new Error((r && r.erro) || "Não foi possível ler esse arquivo.");
      $("#sourceName").textContent = caminho;
      $("#sourceText").textContent = r.conteudo;
    } catch (e) {
      $("#sourceText").textContent = "Erro: " + e.message;
    }
  }

  async function proporAutodesenvolvimento() {
    if (body.dataset.admin !== "true") return;
    const pedido = $("#selfDevRequest").value.trim();
    if (!pedido) { toast("Descreva a melhoria que deseja."); return; }
    planoAutodesenvolvimento = null;
    $("#selfDevApply").classList.add("hidden");
    $("#selfDevPreview").classList.add("hidden");
    $("#selfDevPropose").disabled = true;
    $("#selfDevStatus").textContent = "Iniciando o engenheiro…";
    try {
      const inicio = await comPrazo(pywebview.api.autodesenvolvimento_iniciar(pedido), 8000);
      if (!inicio || !inicio.ok) throw new Error((inicio && inicio.erro) || "Não foi possível iniciar.");
      const jobId = inicio.job_id;
      let r = null;
      const inicioTempo = Date.now();
      for (let tentativa = 0; tentativa < 360; tentativa++) {
        await new Promise(resolve => setTimeout(resolve, 650));
        const estadoJob = await comPrazo(pywebview.api.autodesenvolvimento_status(jobId), 6000);
        if (!estadoJob || !estadoJob.ok) throw new Error((estadoJob && estadoJob.erro) || "A tarefa foi interrompida.");
        const segundos = Math.floor((Date.now() - inicioTempo) / 1000);
        $("#selfDevStatus").textContent = (estadoJob.mensagem || "Trabalhando…") + " · " + segundos + "s";
        if (estadoJob.estado === "concluido") { r = estadoJob.resultado; break; }
        if (estadoJob.estado === "erro") throw new Error(estadoJob.mensagem || "Falha ao gerar a proposta.");
      }
      if (!r) throw new Error("A geração excedeu 4 minutos. Reduza o escopo do pedido ou use um modelo mais rápido.");
      if (!r.ok) throw new Error(r.erro || "Não foi possível gerar a proposta.");
      planoAutodesenvolvimento = r.id;
      const blocos = (r.arquivos || []).map((f) =>
        (f.novo ? "[NOVO ARQUIVO] " : "[ALTERAÇÃO] ") + f.caminho + "\n" + (f.diff || "(sem diff)") );
      $("#selfDevPreview").textContent = r.resumo + "\n\n" + blocos.join("\n\n");
      $("#selfDevPreview").classList.remove("hidden");
      $("#selfDevApply").classList.remove("hidden");
      $("#selfDevStatus").textContent = "Proposta pronta. Revise os arquivos e aprove somente se estiver de acordo.";
    } catch (e) {
      $("#selfDevStatus").textContent = "Não foi possível preparar a proposta: " + e.message;
    } finally {
      $("#selfDevPropose").disabled = false;
    }
  }

  async function aplicarAutodesenvolvimento() {
    if (body.dataset.admin !== "true" || !planoAutodesenvolvimento) return;
    if (!window.confirm("Aplicar as alterações propostas? O Sentinel criará um backup antes e tentará validar o código.")) return;
    const id = planoAutodesenvolvimento;
    $("#selfDevApply").disabled = true;
    $("#selfDevStatus").textContent = "Criando backup, aplicando arquivos e validando…";
    try {
      const r = await comPrazo(pywebview.api.autodesenvolvimento_aplicar(id), 90000);
      if (!r || !r.ok) throw new Error((r && r.erro) || "A aplicação não foi concluída.");
      planoAutodesenvolvimento = null;
      $("#selfDevApply").classList.add("hidden");
      $("#selfDevStatus").textContent = "Atualização aplicada. " + r.validacao + ". Backup: " + r.backup;
      $("#selfDevPreview").textContent += "\n\nAPLICADO COM SUCESSO\n" + (r.arquivos || []).join("\n");
    } catch (e) {
      $("#selfDevStatus").textContent = "Falha: " + e.message + " Verifique se o backup foi preservado.";
    } finally {
      $("#selfDevApply").disabled = false;
    }
  }

  function formatarBytes(valor) {
    const n = Number(valor) || 0;
    if (n < 1024) return n + " B";
    const unidades = ["KB", "MB", "GB", "TB"];
    let v = n, i = -1;
    while (v >= 1024 && i < unidades.length - 1) { v /= 1024; i++; }
    return v.toFixed(1) + " " + unidades[i];
  }

  function formatarTempo(segundos) {
    const s = Math.max(0, Number(segundos) || 0);
    const dias = Math.floor(s / 86400), horas = Math.floor((s % 86400) / 3600);
    const minutos = Math.floor((s % 3600) / 60);
    return dias + "d " + horas + "h " + minutos + "min";
  }

  function atualizarMedidor(id, barra, percentual, detalhe) {
    const p = Math.max(0, Math.min(100, Number(percentual) || 0));
    $(id).textContent = p.toFixed(1) + "%";
    $(barra).style.width = p + "%";
    $(barra).classList.toggle("critico", p >= 90);
    if (detalhe) $(id + "Meta").textContent = detalhe;
  }

  function renderizarDiagnostico(d) {
    atualizarMedidor("#diagCpu", "#diagCpuBar", d.cpu.uso_pct,
      (d.cpu.nucleos_logicos || 0) + " threads" + (d.cpu.frequencia_mhz ? " · " + d.cpu.frequencia_mhz + " MHz" : ""));
    atualizarMedidor("#diagRam", "#diagRamBar", d.memoria.uso_pct,
      formatarBytes(d.memoria.usada_bytes) + " usados de " + formatarBytes(d.memoria.total_bytes));
    atualizarMedidor("#diagDisk", "#diagDiskBar", d.disco.uso_pct,
      formatarBytes(d.disco.livre_bytes) + " livres · " + d.disco.unidade);
    $("#diagUptime").textContent = formatarTempo(d.tempo_ligado_segundos);
    $("#diagUptimeMeta").textContent = d.sistema.nome + " " + d.sistema.versao + " · Python " + d.sistema.python;
    const alertas = d.alertas || [];
    $("#diagHealth").textContent = alertas.length ? alertas.length + " ALERTA(S)" : "SISTEMA ESTÁVEL";
    $("#diagHealth").classList.toggle("warning", alertas.length > 0);
    $("#diagAlerts").textContent = alertas.length
      ? alertas.map(a => "[" + a.nivel.toUpperCase() + "] " + a.item + ": " + a.mensagem).join("\\n")
      : "Nenhum gargalo crítico detectado nesta coleta.";
    $("#diagProcesses").textContent = (d.processos_top_memoria || []).length
      ? d.processos_top_memoria.map(p => p.nome + " · " + p.memoria_pct.toFixed(1) + "% RAM · PID " + p.pid).join("\\n")
      : "Nenhum processo disponível.";
    $("#diagHardware").textContent = "CPU: " + (d.sistema.processador || "não identificado") +
      " · " + d.sistema.nucleos_fisicos + " núcleos físicos / " + d.sistema.nucleos_logicos +
      " lógicos · RAM disponível: " + formatarBytes(d.memoria.disponivel_bytes) +
      (d.bateria.disponivel ? " · Bateria: " + d.bateria.percentual + "%" + (d.bateria.carregando ? " (carregando)" : "") : "");
    $("#diagUpdated").textContent = "Última coleta: " + new Date(d.coletado_em).toLocaleTimeString();
  }

  async function atualizarDiagnostico() {
    if (body.dataset.admin !== "true") return;
    $("#diagRefresh").disabled = true;
    $("#diagUpdated").textContent = "Analisando recursos do computador…";
    try {
      const r = await comPrazo(pywebview.api.diagnostico_sistema(), 12000);
      if (!r || !r.ok) throw new Error((r && r.erro) || "Falha no diagnóstico.");
      renderizarDiagnostico(r.dados);
    } catch (e) {
      $("#diagUpdated").textContent = "Falha: " + e.message;
    } finally {
      $("#diagRefresh").disabled = false;
    }
  }

  async function exportarDiagnostico() {
    if (body.dataset.admin !== "true") return;
    $("#diagExport").disabled = true;
    try {
      const r = await comPrazo(pywebview.api.exportar_diagnostico(), 12000);
      if (!r || !r.ok) throw new Error((r && r.erro) || "Falha ao salvar relatório.");
      $("#diagUpdated").textContent = "Relatório salvo em ~/Sentinel/relatorios/" + r.nome;
      toast("Relatório de diagnóstico salvo neste PC.");
    } catch (e) {
      $("#diagUpdated").textContent = "Falha ao exportar: " + e.message;
    } finally {
      $("#diagExport").disabled = false;
    }
  }

  async function atualizarOtimizador() {
    if (body.dataset.admin !== "true") return;
    $("#optimizerScan").disabled = true;
    $("#optimizerStatus").textContent = "Verificando aplicativos opcionais…";
    $("#optimizerList").textContent = "Analisando…";
    try {
      const r = await comPrazo(pywebview.api.otimizador_listar(), 10000);
      if (!r || !r.ok) throw new Error((r && r.erro) || "Falha ao analisar.");
      const lista = r.processos || [];
      const area = $("#optimizerList");
      area.textContent = "";
      if (!lista.length) {
        const vazio = document.createElement("div");
        vazio.className = "optimizerEmpty";
        vazio.textContent = "Nenhum aplicativo opcional conhecido foi encontrado em segundo plano.";
        area.appendChild(vazio);
      }
      lista.forEach(p => {
        const linha = document.createElement("div");
        linha.className = "optimizerRow";
        const selecionar = document.createElement("input");
        selecionar.type = "checkbox";
        selecionar.className = "optimizerCheck";
        selecionar.dataset.pid = String(p.pid);
        selecionar.addEventListener("change", atualizarSelecaoOtimizador);
        const info = document.createElement("div");
        info.className = "optimizerInfo";
        const nome = document.createElement("strong");
        nome.textContent = p.nome;
        const detalhe = document.createElement("span");
        detalhe.textContent = p.ram_mb.toFixed(1) + " MB de RAM · PID " + p.pid;
        info.append(nome, detalhe);
        const acao = document.createElement("button");
        acao.className = "optimizerClose";
        acao.textContent = "Encerrar";
        acao.dataset.process = p.processo;
        acao.onclick = () => encerrarAppOpcional(p, linha, acao);
        linha.append(selecionar, info, acao);
        area.appendChild(linha);
      });
      $("#optimizerStatus").textContent = lista.length + " processo(s) opcional(is) encontrado(s).";
    } catch (e) {
      $("#optimizerStatus").textContent = "Falha: " + e.message;
      $("#optimizerList").textContent = "Não foi possível analisar os aplicativos.";
    } finally {
      $("#optimizerScan").disabled = false;
    }
  }

  async function encerrarAppOpcional(p, linha, botao) {
    const confirmar = "Encerrar " + p.nome + " (PID " + p.pid + ")?\\n\\nPode interromper downloads, chamadas ou tarefas não salvas. O Sentinel tentará um encerramento normal e não forçará o fechamento.";
    if (!window.confirm(confirmar)) return;
    botao.disabled = true;
    botao.textContent = "Encerrando…";
    try {
      const r = await comPrazo(pywebview.api.otimizador_encerrar(p.pid, p.processo), 7000);
      if (!r || !r.ok) throw new Error((r && r.erro) || "Não foi possível encerrar.");
      linha.remove();
      $("#optimizerStatus").textContent = p.nome + " encerrado. RAM aproximada antes do fechamento: " + r.ram_mb + " MB.";
    } catch (e) {
      botao.disabled = false;
      botao.textContent = "Tentar novamente";
      $("#optimizerStatus").textContent = e.message;
    }
  }

  function atualizarSelecaoOtimizador() {
    const total = $("#optimizerList").querySelectorAll(".optimizerCheck:checked").length;
    $("#optimizerCloseSelected").disabled = total === 0;
    $("#optimizerCloseSelected").textContent = total
      ? "Otimizar " + total + " selecionado(s)"
      : "Otimizar selecionados";
  }

  async function encerrarSelecionados() {
    if (body.dataset.admin !== "true") return;
    const checks = Array.from($("#optimizerList").querySelectorAll(".optimizerCheck:checked"));
    if (!checks.length) return;
    if (!window.confirm("O Sentinel tentará encerrar normalmente " + checks.length +
      " aplicativo(s) opcional(is). Downloads, chamadas ou tarefas não salvas podem ser interrompidos. Continuar?")) return;
    $("#optimizerCloseSelected").disabled = true;
    let encerrados = 0, falhas = [];
    for (const check of checks) {
      const linha = check.closest(".optimizerRow");
      const pid = Number(check.dataset.pid);
      const nome = linha.querySelector(".optimizerClose").dataset.process;
      try {
        const r = await comPrazo(pywebview.api.otimizador_encerrar(pid, nome), 7000);
        if (r && r.ok) { linha.remove(); encerrados++; }
        else falhas.push((r && r.erro) || "PID " + pid);
      } catch (e) { falhas.push(e.message); }
    }
    $("#optimizerStatus").textContent = encerrados + " aplicativo(s) encerrado(s) normalmente." +
      (falhas.length ? " Não encerrados: " + falhas.join("; ") : "");
    atualizarSelecaoOtimizador();
  }

  // ---------------------------------------------------------------- estados
  function mostrarOrbe() {
    body.dataset.view = "orbe";
    estado = "orbe";
    if (orb) orb.modo = pensando ? "pensando" : "idle";
    $("#txt").blur();
  }

  function abrirComposer() {
    if (!pronto) return;
    cancelarVolta();
    body.dataset.view = "composer";
    estado = "composer";
    const t = $("#txt");
    t.focus();
  }

  function mostrarConversa() {
    cancelarVolta();
    body.dataset.view = "conversa";
    estado = "conversa";
    rolar(true);
  }

  function voltarOrbe() {
    if (pensando) return;
    $("#txt").value = "";
    mostrarOrbe();
    if (orb) orb.modo = "idle";
  }

  // ------------------------------------------------------------------ bolhas
  function bolha(texto, quem, tag) {
    const wrap = document.createElement("div");
    wrap.className = "msg " + (quem === "user" ? "user" : "sentinel");
    if (tag === "erro") wrap.classList.add("erro");
    const rotulo = document.createElement("div");
    rotulo.className = "quem";
    rotulo.textContent = quem === "user" ? "VOCÊ" : "SENTINEL";
    const corpo = document.createElement("div");
    corpo.className = "corpo";
    corpo.textContent = texto;
    wrap.appendChild(rotulo);
    wrap.appendChild(corpo);
    $("#thread").appendChild(wrap);
    rolar(true);
    return wrap;
  }

  function confirmacao(wrap) {
    if (!/confirma\?\s*\(sim\s*\/\s*não\)/i.test(wrap.textContent)) return;
    const bar = document.createElement("div");
    bar.className = "simnao";
    for (const [txt, valor] of [["Sim", "sim"], ["Não", "não"]]) {
      const b = document.createElement("button");
      b.textContent = txt;
      b.onclick = () => {
        bar.remove();
        $("#txt").value = valor;
        enviar();
      };
      bar.appendChild(b);
    }
    wrap.appendChild(bar);
    rolar(true);
  }

  function cartoes(ev) {
    const itens = ev.itens || [];
    if (!itens.length) return;
    const grade = !!ev.grade;
    const wrap = document.createElement("div");
    wrap.className = "cards" + (grade ? " grade" : "");
    for (const it of itens) {
      const b = document.createElement("button");
      b.className = "card";
      if (it.img) {
        const im = document.createElement("img");
        im.loading = "lazy";
        im.src = it.img;
        im.onerror = () => im.remove();
        b.appendChild(im);
      }
      const tt = document.createElement("div");
      tt.className = "tit";
      tt.textContent = it.titulo || it.url || "resultado";
      const ss = document.createElement("div");
      ss.className = "site";
      ss.textContent = it.site || (it.resumo || "").slice(0, 90);
      b.appendChild(tt);
      b.appendChild(ss);
      b.onclick = () => {
        if (it.url && it.url.startsWith("http")) pywebview.api.abrir(it.url);
      };
      wrap.appendChild(b);
    }
    $("#thread").appendChild(wrap);
    rolar(true);
  }

  // --------------------------------------------------------------- interação
  function enviar() {
    const t = $("#txt");
    const texto = t.value.trim();
    if (!texto) return;
    if (pensando) { toast("Calma — ainda estou respondendo."); return; }
    t.value = "";
    cancelarVolta();
    // O Python devolve a mensagem do usuário pelo evento "usuario" já
    // mascarada (a chave do dono nunca aparece na tela).
    mostrarConversa();
    pensando = true;
    if (orb) orb.modo = "pensando";
    $("#status").textContent = "PENSANDO";
    pywebview.api.enviar(texto);
  }

  function finalizarStream() {
    if (bolhaStream) {
      bolhaStream.classList.remove("stream");
      const corpo = bolhaStream.querySelector(".corpo");
      if (corpo && !corpo.textContent.trim()) bolhaStream.remove();
      bolhaStream = null;
    }
    pensando = false;
    if (orb) orb.modo = "idle";
    $("#status").textContent = "PRONTO";
    agendarVolta(20000);
  }

  // ----------------------------------------------------------------- eventos
  function tratar(ev) {
    if (!ev || !ev.tipo) return;
    switch (ev.tipo) {
      case "usuario": {
        bolha(ev.texto || "", "user");
        rolar(true);
        break;
      }
      case "mensagem": {
        const w = bolha(ev.texto || "", "sentinel", ev.tag);
        if (ev.tag !== "erro") confirmacao(w);
        break;
      }
      case "pedaco": {
        if (!bolhaStream) {
          bolhaStream = bolha("", "sentinel");
          bolhaStream.classList.add("stream");
        }
        bolhaStream.querySelector(".corpo").textContent += ev.texto || "";
        rolar(false);
        break;
      }
      case "fim":
        finalizarStream();
        break;
      case "cartoes":
        cartoes(ev);
        break;
      case "limpar":
        $("#thread").innerHTML = "";
        bolhaStream = null;
        pensando = false;
        voltarOrbe();
        break;
      case "abrir":
        toast("Abrindo no navegador…");
        break;
      case "admin":
        definirAdmin(!!ev.ativo);
        if (ev.ativo) {
          toast("Acesso liberado.");
          abrirPainelAdmin();
        } else {
          toast("Acesso encerrado.");
        }
        break;
      case "sair":
        break;
    }
  }

  async function poll() {
    try {
      const evs = await comPrazo(pywebview.api.eventos(), 4000);
      if (Array.isArray(evs)) evs.forEach(tratar);
    } catch (e) { /* ponte ainda não pronta */ }
    setTimeout(poll, pensando ? 45 : 140);
  }

  // ------------------------------------------------------------------ início
  async function puxarContexto(tentativa) {
    tentativa = tentativa || 0;
    try {
      const r = await comPrazo(pywebview.api.contexto(), 12000);
      const ctx = $("#ctx");
      if (r && r.linha) {
        ctx.textContent = r.linha;
        ctx.classList.add("on");
        return;
      }
    } catch (e) { /* ponte ou internet ainda não pronta */ }
    if (tentativa < 8) setTimeout(() => puxarContexto(tentativa + 1), 900);
  }

  async function iniciarInterface() {
    if (pronto || tentando) return;
    tentando = true;
    try {
      if (!window.pywebview || !pywebview.api) throw new Error("ponte");
      dados = await comPrazo(pywebview.api.estado(), 4000);
      if (!dados || !dados.app) throw new Error("ponte");
    } catch (e) {
      tentando = false;
      // a ponte pode demorar alguns instantes: tenta de novo sem desistir
      setTimeout(iniciarInterface, 350);
      return;
    }
    tentando = false;
    pronto = true;

    $("#versao").textContent = dados.versao || "";
    definirAdmin(!!dados.dono);
    if (dados.nome) {
      $("#sub").textContent = "Olá, " + dados.nome + ". Como posso ajudar?";
    }

    // identidade
    let liberado = !!dados.liberado;
    if (!liberado) {
      $("#splash").classList.remove("hidden");
      orbSplash = new Orbe($("#orbSplash"), { raio: 0.26 });
      $("#senha").focus();
    } else {
      começar();
    }

    puxarContexto();
    timerCtx = setInterval(puxarContexto, 5 * 60 * 1000);
    poll();
  }

  function começar() {
    $("#splash").classList.add("hidden");
    if (orbSplash) { orbSplash.rodando = false; orbSplash = null; }
    if (!orb) orb = new Orbe($("#orb"), { raio: 0.25 });
    body.dataset.view = "orbe";
    if (!dados.nome) {
      $("#nomeBox").classList.remove("hidden");
      $("#nomeInput").focus();
    }
  }

  async function entrar() {
    const senha = $("#senha").value;
    if (!senha) return;
    $("#senhaMsg").textContent = "Conferindo…";
    const r = await comPrazo(pywebview.api.entrar(senha), 8000);
    if (r && r.ok) {
      $("#senhaMsg").textContent = "";
      dados.liberado = true;
      começar();
      puxarContexto();
    } else {
      $("#senhaMsg").textContent = "Senha incorreta.";
      $("#senha").value = "";
      $("#senha").focus();
    }
  }

  async function salvarNome() {
    const nome = $("#nomeInput").value.trim();
    if (!nome) return;
    await pywebview.api.definir_nome(nome);
    dados.nome = nome;
    $("#sub").textContent = "Olá, " + nome + ". Como posso ajudar?";
    $("#nomeBox").classList.add("hidden");
    toast("Prazer, " + nome + ".");
  }

  // --------------------------------------------------------------- atalhos
  document.addEventListener("keydown", (e) => {
    if (!pronto) return;
    if (e.key === "Escape") {
      if (estado === "conversa") { voltarOrbe(); }
      else if (estado === "composer") { $("#txt").value = ""; voltarOrbe(); }
      return;
    }
    if (e.key === "Enter" && e.target === $("#txt")) {
      e.preventDefault();
      enviar();
      return;
    }
    if (e.target === $("#txt") || e.target.tagName === "INPUT") return;
    if (estado === "orbe" && !e.ctrlKey && !e.altKey && !e.metaKey && e.key.length === 1) {
      abrirComposer();
      $("#txt").value = e.key;
      e.preventDefault();
    }
  });

  document.addEventListener("click", (e) => {
    if (e.target.closest("button, input, a, .card")) return;
    if (estado === "orbe") abrirComposer();
  });

  window.addEventListener("pywebviewready", iniciarInterface);
  setTimeout(iniciarInterface, 800);
  setInterval(() => { if (!pronto) iniciarInterface(); }, 1200);
  setTimeout(() => {
    if (!pronto) {
      $("#sub").textContent = "Não consegui falar com o núcleo. Feche e abra o Sentinel de novo.";
    }
  }, 6000);

  // quando a janela volta a aparecer, desenha já (o navegador pausa o rAF oculto)
  document.addEventListener("visibilitychange", () => {
    if (!document.hidden && orb) orb._desenhar(performance.now() / 1000);
  });

  // ponte para testes e, no futuro, para a voz
  window.SentinelUI = {
    falar(texto) {
      $("#txt").value = texto || "";
      abrirComposer();
      enviar();
    },
    orbe: voltarOrbe,
    composer: abrirComposer,
    redesenhar() { if (orb) orb._desenhar(performance.now() / 1000); },
  };

  // ---------------------------------------------------------------- ligações
  window.addEventListener("DOMContentLoaded", () => {
    $("#clock").textContent = agora();    setInterval(() => { $("#clock").textContent = agora(); }, 15000);

    $("#send").onclick = enviar;
    $("#donoTag").onclick = abrirPainelAdmin;
    $("#adminClose").onclick = () => $("#adminPanel").classList.add("hidden");
    $("#providerApply").onclick = aplicarProvedor;
    $("#sourceLoad").onclick = carregarCodigo;
    $("#optimizerScan").onclick = atualizarOtimizador;
    $("#optimizerCloseSelected").onclick = encerrarSelecionados;
    $("#diagRefresh").onclick = atualizarDiagnostico;
    $("#diagExport").onclick = exportarDiagnostico;
    $("#selfDevPropose").onclick = proporAutodesenvolvimento;
    $("#selfDevApply").onclick = aplicarAutodesenvolvimento;
    $("#adminExit").onclick = () => {
      $("#adminPanel").classList.add("hidden");
      $("#txt").value = "dono off";
      enviar();
    };
    $("#btnMin").onclick = () => pywebview.api.minimizar();
    $("#btnClose").onclick = () => pywebview.api.sair();
    $("#irOrbe").onclick = voltarOrbe;
    $("#entrarBtn").onclick = entrar;
    $("#senha").addEventListener("keydown", (e) => { if (e.key === "Enter") entrar(); });
    $("#nomeBtn").onclick = salvarNome;
    $("#nomeInput").addEventListener("keydown", (e) => { if (e.key === "Enter") salvarNome(); });

    document.querySelectorAll(".chip").forEach((b) => {
      b.onclick = () => {
        if (pensando) return;
        $("#txt").value = b.dataset.cmd;
        enviar();
      };
    });

    $("#txt").addEventListener("input", () => {
      cancelarVolta();
      if (estado !== "conversa") {
        body.dataset.view = "composer";
        estado = "composer";
      }
    });
  });
})();
