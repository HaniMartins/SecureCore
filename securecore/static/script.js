const SVG_NS = "http://www.w3.org/2000/svg";

let modoAtual = "cifrar";
let passosSimulacao = [];
let indicePasso = -1;
let timerAuto = null;
let ultimoRegistroId = null;
let ultimoResultado = null;
let timerAlerta = null;

// Controle de Zoom e Pan do SVG
let svgScale = 1;
let svgTranslate = { x: 0, y: 0 };
let ajustePendente = true;
let isDragging = false;
let dragStart = { x: 0, y: 0 };

document.addEventListener("DOMContentLoaded", () => {
  document.getElementById("input-mensagem").addEventListener("input", atualizarContador);
  inicializarPanSVG();
  carregarFiliais();
  carregarFila();
  carregarHistorico();
});

/* ------------------------------------------------------------ utilitários */
function esc(valor) {
  return String(valor ?? "")
    .replace(/&/g, "&amp;")
    .replace(/</g, "&lt;")
    .replace(/>/g, "&gt;")
    .replace(/"/g, "&quot;");
}

function visivel(ch) {
  return ch === " " ? "␣" : ch;
}

function mostrarAlerta(msg, tipo = "erro") {
  const box = document.getElementById("alerta-box");
  box.textContent = msg;
  box.className = `alerta ${tipo}`;
  clearTimeout(timerAlerta);
  timerAlerta = setTimeout(() => box.classList.add("oculto"), 5000);
}

async function api(url, opcoes = {}) {
  try {
    const res = await fetch(url, opcoes);
    let data = {};
    try { data = await res.json(); } catch { data = {}; }
    return { ok: res.ok, data };
  } catch (e) {
    mostrarAlerta("Não foi possível comunicar com o servidor.");
    return { ok: false, data: {} };
  }
}

function postJSON(url, corpo) {
  return api(url, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(corpo),
  });
}

/* ------------------------------------------------------------ entrada */
function atualizarContador() {
  const len = document.getElementById("input-mensagem").value.length;
  document.getElementById("contador-chars").textContent = `${len} / 100`;
}

function definirModo(modo) {
  modoAtual = modo;
  document.getElementById("btn-modo-cifrar").classList.toggle("ativo", modo === "cifrar");
  document.getElementById("btn-modo-decifrar").classList.toggle("ativo", modo === "decifrar");
}

async function colarTexto() {
  try {
    const texto = await navigator.clipboard.readText();
    document.getElementById("input-mensagem").value = texto;
    atualizarContador();
  } catch {
    mostrarAlerta("Permissão de área de transferência negada pelo navegador.");
  }
}

function selecionarTexto() {
  const el = document.getElementById("input-mensagem");
  el.focus();
  el.select();
}

function limparTexto() {
  document.getElementById("input-mensagem").value = "";
  atualizarContador();
}

async function importarArquivo(event) {
  const file = event.target.files[0];
  if (!file) return;
  const formData = new FormData();
  formData.append("arquivo", file);

  const { ok, data } = await api("/api/importar", { method: "POST", body: formData });
  if (!ok) {
    mostrarAlerta(data.erro || "Erro ao importar arquivo.");
  } else {
    document.getElementById("input-mensagem").value = data.texto;
    atualizarContador();
    mostrarAlerta(`Arquivo '${data.arquivo}' carregado!`, "sucesso");
  }
  event.target.value = "";
}

function obterPayloadEntrada() {
  const texto = document.getElementById("input-mensagem").value;
  const filial = document.getElementById("select-filial").value;
  const prioridade = parseInt(document.getElementById("select-prioridade").value, 10);
  if (!texto) {
    mostrarAlerta("A mensagem não pode estar vazia.");
    return null;
  }
  if (modoAtual === "cifrar" && texto.length > 100) {
    mostrarAlerta("A mensagem deve ter no máximo 100 caracteres.");
    return null;
  }
  if (!filial) {
    mostrarAlerta("Selecione uma filial.");
    return null;
  }
  return { texto, modo: modoAtual, filial, prioridade };
}

/* ------------------------------------------------------------ simulação */
async function executarSimulacao(instantaneo) {
  pararAutoPlay();
  const payload = obterPayloadEntrada();
  if (!payload) return;

  const { ok, data } = await postJSON("/api/simular", payload);
  if (!ok) return mostrarAlerta(data.erro || "Erro ao simular.");

  passosSimulacao = data.passos;
  indicePasso = instantaneo ? passosSimulacao.length - 1 : 0;
  ajustePendente = true;
  atualizarBotoesSimulacao();
  renderizarPassoAtual();
  exibirResultadoFinal(data);
  carregarHistorico();
}

function executarInstantaneo() { return executarSimulacao(true); }
function iniciarSimulacao() { return executarSimulacao(false); }

function atualizarBotoesSimulacao() {
  const temPassos = passosSimulacao.length > 0;
  document.getElementById("btn-anterior").disabled = !temPassos || indicePasso <= 0;
  document.getElementById("btn-proximo").disabled = !temPassos || indicePasso >= passosSimulacao.length - 1;
  document.getElementById("btn-auto").disabled = !temPassos;
  document.getElementById("btn-reiniciar").disabled = !temPassos;
}

function proximoPasso() {
  if (indicePasso < passosSimulacao.length - 1) {
    indicePasso++;
    atualizarBotoesSimulacao();
    renderizarPassoAtual();
  } else {
    pararAutoPlay();
  }
}

function passoAnterior() {
  if (indicePasso > 0) {
    indicePasso--;
    atualizarBotoesSimulacao();
    renderizarPassoAtual();
  }
}

function reiniciarSimulacao() {
  pararAutoPlay();
  if (passosSimulacao.length > 0) {
    indicePasso = 0;
    atualizarBotoesSimulacao();
    renderizarPassoAtual();
  }
}

function alternarAutoPlay() {
  if (timerAuto) {
    pararAutoPlay();
    return;
  }
  if (indicePasso >= passosSimulacao.length - 1) {
    indicePasso = 0;
    atualizarBotoesSimulacao();
    renderizarPassoAtual();
  }
  document.getElementById("btn-auto").textContent = "⏸ Pausar";
  timerAuto = setInterval(() => {
    if (indicePasso < passosSimulacao.length - 1) {
      proximoPasso();
    } else {
      pararAutoPlay();
    }
  }, 700);
}

function pararAutoPlay() {
  if (timerAuto) {
    clearInterval(timerAuto);
    timerAuto = null;
  }
  document.getElementById("btn-auto").textContent = "▶ Execução Automática (700ms)";
}

function renderizarPassoAtual() {
  const total = passosSimulacao.length;
  const p = passosSimulacao[indicePasso];
  if (!p) return;
  document.getElementById("contador-passo").textContent = `Passo ${indicePasso + 1} de ${total}`;

  // Faixa de caracteres
  const faixa = document.getElementById("faixa-caracteres");
  faixa.innerHTML = "";
  passosSimulacao.forEach((item, idx) => {
    const div = document.createElement("div");
    div.className = "char-box";
    if (idx < indicePasso) div.classList.add("processado");
    if (idx === indicePasso) div.classList.add("atual");
    div.innerHTML = `<span>${esc(visivel(item.caractere))}</span><small>${idx}</small>`;
    faixa.appendChild(div);
  });

  // Detalhes matemáticos
  const charVis = p.caractere === " " ? "␣ (espaço)" : p.caractere;
  const resVis = p.caractere_resultado === " " ? "␣ (espaço)" : p.caractere_resultado;
  document.getElementById("info-passo").innerHTML = `
    <p><strong>Caractere [${p.indice}]:</strong> "${esc(charVis)}" (ord: ${p.codigo_entrada})</p>
    <p><strong>Chave inserida na AVL:</strong> ${p.chave_inserida}</p>
    <p><strong>Rotação na inserção:</strong> ${esc(p.rotacao)}</p>
    <p><strong>K_pre[${p.indice}]:</strong> ${p.k_pre} | <strong>K_pos[${p.indice}]:</strong> ${p.k_pos}</p>
    <p><strong>Shift:</strong> (${p.k_pre} + ${p.k_pos}) mod 256 = <strong>${p.shift}</strong></p>
    <p><strong>Código resultante:</strong> ${p.codigo_resultado} → "${esc(resVis)}"</p>
  `;
  document.getElementById("perc-pre").textContent = JSON.stringify(p.pre_ordem);
  document.getElementById("perc-em").textContent = JSON.stringify(p.em_ordem);

  desenharAVL(p.arvore, p.chave_inserida);
}

/* ------------------------------------------------------------ desenho da AVL */
function desenharAVL(raiz, chaveAtual) {
  const svg = document.getElementById("svg-avl");
  svg.innerHTML = "";
  if (!raiz) return;

  const DX = 48, DY = 68, R = 22;
  const nos = [];
  let contador = 0;

  // Layout: x pela posição em-ordem, y pela profundidade (nunca sobrepõe nós)
  (function posicionar(no, nivel) {
    if (!no) return;
    posicionar(no.esquerda, nivel + 1);
    no.__x = R + contador * DX;
    no.__y = R + 8 + nivel * DY;
    no.__nivel = nivel;
    contador++;
    nos.push(no);
    posicionar(no.direita, nivel + 1);
  })(raiz, 0);

  const larguraArvore = R * 2 + (contador - 1) * DX;
  const alturaArvore = Math.max(...nos.map(n => n.__y)) + R + 8;
  const larguraSvg = svg.clientWidth || 600;
  const alturaSvg = svg.clientHeight || 360;

  if (ajustePendente) {
    svgScale = Math.min(1, (larguraSvg - 20) / larguraArvore, (alturaSvg - 10) / alturaArvore);
    svgTranslate = {
      x: (larguraSvg - larguraArvore * svgScale) / 2,
      y: 5,
    };
    ajustePendente = false;
  }

  const g = document.createElementNS(SVG_NS, "g");
  g.setAttribute("id", "avl-viewport");
  g.setAttribute("transform", `translate(${svgTranslate.x}, ${svgTranslate.y}) scale(${svgScale})`);
  svg.appendChild(g);

  // arestas primeiro, para ficarem atrás dos nós
  nos.forEach(no => {
    [no.esquerda, no.direita].forEach(filho => {
      if (filho) criarLinha(g, no.__x, no.__y, filho.__x, filho.__y);
    });
  });

  nos.forEach(no => {
    let cor = "#10b981"; // processado
    if (no.chave === chaveAtual) cor = "#f59e0b"; // nó atual
    else if (no.__nivel === 0) cor = "#3b82f6"; // raiz

    const circle = document.createElementNS(SVG_NS, "circle");
    circle.setAttribute("cx", no.__x);
    circle.setAttribute("cy", no.__y);
    circle.setAttribute("r", R);
    circle.setAttribute("fill", cor);
    circle.setAttribute("stroke", "#0f172a");
    circle.setAttribute("stroke-width", "2");
    g.appendChild(circle);

    const txtChave = document.createElementNS(SVG_NS, "text");
    txtChave.setAttribute("x", no.__x);
    txtChave.setAttribute("y", no.__y - 3);
    txtChave.setAttribute("text-anchor", "middle");
    txtChave.setAttribute("fill", "#ffffff");
    txtChave.setAttribute("font-size", "10");
    txtChave.setAttribute("font-weight", "bold");
    txtChave.textContent = no.chave;
    g.appendChild(txtChave);

    const txtChar = document.createElementNS(SVG_NS, "text");
    txtChar.setAttribute("x", no.__x);
    txtChar.setAttribute("y", no.__y + 11);
    txtChar.setAttribute("text-anchor", "middle");
    txtChar.setAttribute("fill", "#f8fafc");
    txtChar.setAttribute("font-size", "11");
    txtChar.textContent = visivel(no.caractere);
    g.appendChild(txtChar);
  });
}

function criarLinha(grupo, x1, y1, x2, y2) {
  const line = document.createElementNS(SVG_NS, "line");
  line.setAttribute("x1", x1);
  line.setAttribute("y1", y1);
  line.setAttribute("x2", x2);
  line.setAttribute("y2", y2);
  line.setAttribute("stroke", "#475569");
  line.setAttribute("stroke-width", "2");
  grupo.appendChild(line);
}

function ajustarZoom(delta) {
  svgScale = Math.max(0.2, Math.min(2.5, svgScale + delta));
  aplicarTransformSVG();
}

function centralizarSVG() {
  ajustePendente = true;
  if (passosSimulacao.length > 0) renderizarPassoAtual();
}

function aplicarTransformSVG() {
  const g = document.getElementById("avl-viewport");
  if (g) g.setAttribute("transform", `translate(${svgTranslate.x}, ${svgTranslate.y}) scale(${svgScale})`);
}

function inicializarPanSVG() {
  const svg = document.getElementById("svg-avl");
  svg.addEventListener("mousedown", (e) => {
    isDragging = true;
    dragStart = { x: e.clientX - svgTranslate.x, y: e.clientY - svgTranslate.y };
  });
  window.addEventListener("mousemove", (e) => {
    if (!isDragging) return;
    svgTranslate = { x: e.clientX - dragStart.x, y: e.clientY - dragStart.y };
    aplicarTransformSVG();
  });
  window.addEventListener("mouseup", () => { isDragging = false; });
  svg.addEventListener("wheel", (e) => {
    e.preventDefault();
    ajustarZoom(e.deltaY < 0 ? 0.1 : -0.1);
  }, { passive: false });
}

/* ------------------------------------------------------------ resultado / exportação */
function exibirResultadoFinal(data) {
  ultimoRegistroId = data.id;
  ultimoResultado = data;
  document.getElementById("output-resultado").value = data.resultado;

  const temId = data.id !== null && data.id !== undefined;
  document.getElementById("btn-exp-txt").disabled = !temId;
  document.getElementById("btn-exp-bat").disabled = !temId;

  const tipo = data.modo === "cifrar" ? "Cifragem" : "Decifragem";
  const mensagem =
    `SecureCore Enterprise\nOperação: ${tipo}\nData/Hora: ${data.data_hora}\nConteúdo:\n${data.resultado}`;

  const wa = document.getElementById("link-whatsapp");
  wa.href = "https://wa.me/?text=" + encodeURIComponent(mensagem);
  wa.classList.remove("disabled-link");

  const mail = document.getElementById("link-email");
  mail.href = "mailto:?subject=" + encodeURIComponent(`SecureCore - ${tipo}`) +
    "&body=" + encodeURIComponent(mensagem);
  mail.classList.remove("disabled-link");
}

async function copiarResultado() {
  const texto = document.getElementById("output-resultado").value;
  if (!texto) return mostrarAlerta("Não há resultado para copiar.");
  try {
    await navigator.clipboard.writeText(texto);
    mostrarAlerta("Resultado copiado!", "sucesso");
  } catch {
    const el = document.getElementById("output-resultado");
    el.select();
    document.execCommand("copy");
    mostrarAlerta("Resultado copiado!", "sucesso");
  }
}

function exportarArquivo(formato, id = ultimoRegistroId) {
  if (id === null || id === undefined) return mostrarAlerta("Execute uma operação antes de exportar.");
  window.location.href = `/api/historico/${id}/exportar?formato=${formato}`;
}

/* ------------------------------------------------------------ filiais (hash) */
async function carregarFiliais() {
  const { ok, data } = await api("/api/filiais");
  if (!ok) return;

  const select = document.getElementById("select-filial");
  const atual = select.value;
  select.innerHTML = "";
  data.filiais.forEach(f => {
    const opt = document.createElement("option");
    opt.value = f.codigo;
    opt.textContent = `${f.codigo} — ${f.nome} (seed ${f.seed})`;
    select.appendChild(opt);
  });
  if (atual && data.filiais.some(f => f.codigo === atual)) select.value = atual;

  document.getElementById("info-hash").textContent =
    `Capacidade: ${data.capacidade} | Fator de carga: ${data.fator_carga} | Filiais ativas: ${data.filiais.length}`;

  const painel = document.getElementById("painel-hash");
  painel.innerHTML = "";
  data.tabela.forEach(slot => {
    const div = document.createElement("div");
    div.className = `slot-hash ${slot.estado}`;
    if (slot.estado === "ocupada") {
      const botao = slot.codigo === "MATRIZ"
        ? ""
        : ` <button type="button" class="btn mini perigo" onclick="removerFilial('${esc(slot.codigo)}')">×</button>`;
      div.innerHTML = `<strong>[${slot.indice}] ${esc(slot.codigo)}</strong>${botao}<br>
        ${esc(slot.nome)}<br><small>seed ${slot.seed}</small>`;
    } else {
      div.innerHTML = `<strong>[${slot.indice}]</strong> ${slot.estado === "removida" ? "removida" : "vazia"}`;
    }
    painel.appendChild(div);
  });
}

async function cadastrarFilial(event) {
  event.preventDefault();
  const codigo = document.getElementById("nova-filial-cod").value;
  const nome = document.getElementById("nova-filial-nome").value;
  const seed = parseInt(document.getElementById("nova-filial-seed").value, 10);

  const { ok, data } = await postJSON("/api/filiais", { codigo, nome, seed });
  if (!ok) return mostrarAlerta(data.erro || "Erro ao salvar filial.");
  mostrarAlerta(data.mensagem, "sucesso");
  event.target.reset();
  carregarFiliais();
}

async function removerFilial(codigo) {
  const { ok, data } = await api(`/api/filiais/${encodeURIComponent(codigo)}`, { method: "DELETE" });
  if (!ok) return mostrarAlerta(data.erro || "Erro ao remover filial.");
  mostrarAlerta(data.mensagem, "sucesso");
  carregarFiliais();
}

/* ------------------------------------------------------------ fila (heap) */
async function carregarFila() {
  const { ok, data } = await api("/api/fila");
  if (!ok) return;
  renderizarFila(data.vetor);
}

function renderizarFila(vetor) {
  const painel = document.getElementById("painel-heap");
  painel.innerHTML = "";
  if (!vetor.length) {
    painel.innerHTML = '<p class="muted">Fila vazia.</p>';
    return;
  }
  vetor.forEach(v => {
    const div = document.createElement("div");
    div.className = "item-heap";
    const texto = v.item.texto.length > 30 ? v.item.texto.slice(0, 30) + "…" : v.item.texto;
    div.innerHTML = `<span><strong>[${v.indice}]</strong> prio ${v.prioridade} · chegada #${v.ordem_chegada}
      · ${esc(v.item.modo)} · ${esc(v.item.filial)}</span><code>${esc(texto)}</code>`;
    painel.appendChild(div);
  });
}

async function enfileirarMensagem() {
  const payload = obterPayloadEntrada();
  if (!payload) return;
  const { ok, data } = await postJSON("/api/fila", payload);
  if (!ok) return mostrarAlerta(data.erro || "Erro ao enfileirar.");
  mostrarAlerta(data.mensagem, "sucesso");
  renderizarFila(data.vetor);
}

async function processarFila(todos) {
  const { ok, data } = await api(`/api/fila/processar${todos ? "?todos=1" : ""}`, { method: "POST" });
  if (!ok) return mostrarAlerta(data.erro || "Erro ao processar a fila.");

  renderizarFila(data.vetor);
  const erros = data.processados.filter(p => p.erro);
  const feitos = data.processados.filter(p => !p.erro);
  if (feitos.length) {
    const ultimo = feitos[feitos.length - 1];
    exibirResultadoFinal(ultimo);
  }
  mostrarAlerta(
    `${feitos.length} mensagem(ns) processada(s). Restantes na fila: ${data.restantes}.` +
      (erros.length ? ` ${erros.length} com erro: ${erros[0].erro}` : ""),
    erros.length ? "erro" : "sucesso"
  );
  carregarHistorico();
}

/* ------------------------------------------------------------ histórico (rubro-negra) */
async function carregarHistorico() {
  const de = document.getElementById("filtro-de").value;
  const ate = document.getElementById("filtro-ate").value;
  const params = new URLSearchParams();
  if (de) params.set("de", de);
  if (ate) params.set("ate", ate);

  const { ok, data } = await api("/api/historico" + (params.toString() ? "?" + params : ""));
  if (!ok) return mostrarAlerta(data.erro || "Erro ao carregar histórico.");

  const tbody = document.getElementById("tabela-historico");
  tbody.innerHTML = "";
  if (!data.registros.length) {
    tbody.innerHTML = '<tr><td colspan="7" class="muted">Nenhum registro.</td></tr>';
    return;
  }
  data.registros.forEach(r => {
    const tr = document.createElement("tr");
    tr.innerHTML = `
      <td>${r.id}</td>
      <td>${esc(r.data_hora)}</td>
      <td>${esc(r.modo)}</td>
      <td>${esc(r.filial)} (${r.seed})</td>
      <td><code>${esc(r.entrada.length > 25 ? r.entrada.slice(0, 25) + "…" : r.entrada)}</code></td>
      <td><code>${esc(r.resultado.length > 25 ? r.resultado.slice(0, 25) + "…" : r.resultado)}</code></td>
      <td>
        <button type="button" class="btn mini sec" onclick="exportarArquivo('txt', ${r.id})">.txt</button>
        <button type="button" class="btn mini sec" onclick="exportarArquivo('bat', ${r.id})">.bat</button>
      </td>`;
    tbody.appendChild(tr);
  });
}

function limparFiltroHistorico() {
  document.getElementById("filtro-de").value = "";
  document.getElementById("filtro-ate").value = "";
  carregarHistorico();
}
