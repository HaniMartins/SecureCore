let modoAtual = "cifrar";
let passosSimulacao = [];
let indicePasso = -1;
let timerAuto = null;
let ultimoRegistroId = null;

// Controle de Zoom e Pan do SVG
let svgScale = 1;
let svgTranslate = { x: 0, y: 0 };
let isDragging = false;
let dragStart = { x: 0, y: 0 };

document.addEventListener("DOMContentLoaded", () => {
  const inputMsg = document.getElementById("input-mensagem");
  inputMsg.addEventListener("input", atualizarContador);
  inicializarPanSVG();
  carregarFiliais();
  carregarFila();
  carregarHistorico();
});

function mostrarAlerta(msg, tipo = "erro") {
  const box = document.getElementById("alerta-box");
  box.textContent = msg;
  box.className = `alerta ${tipo}`;
  setTimeout(() => box.classList.add("oculto"), 5000);
}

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

  const res = await fetch("/api/importar", { method: "POST", body: formData });
  const data = await res.json();
  if (!res.ok) {
    mostrarAlerta(data.erro || "Erro ao importar arquivo.");
  } else {
    document.getElementById("input-mensagem").value = data.texto;
    atualizarContador();
    mostrarAlerta(`Arquivo '${data.arquivo}' carregado!`, "sucesso");
  }
  event.target.value = "";
}

async function executarInstantaneo() {
  pararAutoPlay();
  const payload = obterPayloadEntrada();
  if (!payload) return;

  const res = await fetch("/api/simular", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(payload)
  });
  const data = await res.json();
  if (!res.ok) return mostrarAlerta(data.erro);

  passosSimulacao = data.passos;
  indicePasso = passosSimulacao.length - 1;
  atualizarBotoesSimulacao();
  renderizarPassoAtual();
  exibirResultadoFinal(data);
  carregarHistorico();
}

async function iniciarSimulacao() {
  pararAutoPlay();
  const payload = obterPayloadEntrada();
  if (!payload) return;

  const res = await fetch("/api/simular", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(payload)
  });
  const data = await res.json();
  if (!res.ok) return mostrarAlerta(data.erro);

  passosSimulacao = data.passos;
  indicePasso = 0;
  atualizarBotoesSimulacao();
  renderizarPassoAtual();
  exibirResultadoFinal(data);
  carregarHistorico();
}

function obterPayloadEntrada() {
  const texto = document.getElementById("input-mensagem").value;
  const filial = document.getElementById("select-filial").value;
  if (!texto) {
    mostrarAlerta("Digite ou cole uma mensagem antes de executar.");
    return null;
  }
  return { texto, modo: modoAtual, filial };
}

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
  } else {
    if (indicePasso >= passosSimulacao.length - 1) indicePasso = -1;
    document.getElementById("btn-auto").textContent = "⏸ Pausar";
    timerAuto = setInterval(() => {
      if (indicePasso < passosSimulacao.length - 1) {
        proximoPasso();
      } else {
        pararAutoPlay();
      }
    }, 700);
  }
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
  document.getElementById("contador-passo").textContent = `Passo ${indicePasso + 1} de ${total}`;

  // Faixa de caracteres
  const faixa = document.getElementById("faixa-caracteres");
  faixa.innerHTML = "";
  passosSimulacao.forEach((item, idx) => {
    const div = document.createElement("div");
    div.className = "char-box";
    if (idx < indicePasso) div.classList.add("processado");
    if (idx === indicePasso) div.classList.add("atual");
    const visChar = item.caractere === " " ? "␣" : item.caractere;
    div.innerHTML = `<span>${visChar}</span><small>${idx}</small>`;
    faixa.appendChild(div);
  });

  // Detalhes matemáticos
  const charVis = p.caractere === " " ? "␣ (espaço)" : p.caractere;
  const resVis = p.caractere_resultado === " " ? "␣ (espaço)" : p.caractere_resultado;
  document.getElementById("info-passo").innerHTML = `
    <p><strong>Caractere [${p.indice}]:</strong> "${charVis}" (ord: ${p.codigo_entrada})</p>
    <p><strong>Chave inserida na AVL:</strong> ${p.chave_inserida}</p>
    <p><strong>Rotação na inserção:</strong> ${p.rotacao}</p>
    <p><strong>K_pre[${p.indice}]:</strong> ${p.k_pre} | <strong>K_pos[${p.indice}]:</strong> ${p.k_pos}</p>
    <p><strong>Shift:</strong> (${p.k_pre} + ${p.k_pos}) mod 256 = <strong>${p.shift}</strong></p>
    <p><strong>Código Resultante:</strong> ${p.codigo_resultado} → "${resVis}"</p>
  `;
  document.getElementById("perc-pre").textContent = JSON.stringify(p.pre_ordem);
  document.getElementById("perc-em").textContent = JSON.stringify(p.em_ordem);

  desenharAVL(p.arvore, p.chave_inserida);
}

function desenharAVL(raiz, chaveAtual) {
  const svg = document.getElementById("svg-avl");
  svg.innerHTML = "";
  if (!raiz) return;

  const g = document.createElementNS("http://w3.org", "g");
  g.setAttribute("id", "avl-viewport");
  g.setAttribute("transform", `translate(${svgTranslate.x}, ${svgTranslate.y}) scale(${svgScale})`);
  svg.appendChild(g);

  const largura = svg.clientWidth || 600;
  function desenharNo(no, x, y, offset, isRaiz) {
    if (!no) return;

    if (no.esquerda) {
      const xEsq = x - offset;
      const yEsq = y + 65;
      criarLinha(g, x, y, xEsq, yEsq);
      desenharNo(no.esquerda, xEsq, yEsq, offset * 0.52, false);
    }
    if (no.direita) {
      const xDir = x + offset;
      const yDir = y + 65;
      criarLinha(g, x, y, xDir, yDir);
      desenharNo(no.direita, xDir, yDir, offset * 0.52, false);
    }

    let cor = "#10b981"; // processado
    if (no.chave === chaveAtual) cor = "#f59e0b"; // nó atual
    else if (isRaiz) cor = "#3b82f6"; // raiz

    const circle = document.createElementNS("http://w3.org", "circle");
    circle.setAttribute("cx", x);
    circle.setAttribute("cy", y);
    circle.setAttribute("r", 22);
    circle.setAttribute("fill", cor);
    circle.setAttribute("stroke", "#0f172a");
    circle.setAttribute("stroke-width", "2");
    g.appendChild(circle);

    const txtChave = document.createElementNS("http://w3.org", "text");
    txtChave.setAttribute("x", x);
    txtChave.setAttribute("y", y - 3);
    txtChave.setAttribute("text-anchor", "middle");
    txtChave.setAttribute("fill", "#ffffff");
    txtChave.setAttribute("font-size", "10");
    txtChave.setAttribute("font-weight", "bold");
    txtChave.textContent = no.chave;
    g.appendChild(txtChave);

    const txtChar = document.createElementNS("http://w3.org", "text");
    txtChar.setAttribute("x", x);
    txtChar.setAttribute("y", y + 11);
    txtChar.setAttribute("text-anchor", "middle");
    txtChar.setAttribute("fill", "#f8fafc");
    txtChar.setAttribute("font-size", "11");
    txtChar.textContent = no.caractere === " " ? "␣" : no.caractere;
    g.appendChild(txtChar);
  }

  desenharNo(raiz, largura / 2, 40, largura / 4.2, true);
}

function criarLinha(grupo, x1, y1, x2, y2) {
  const line = document.createElementNS("http://w3.org", "line");
  line.setAttribute("x1", x1);
  line.setAttribute("y1", y1);
  line.setAttribute("x2", x2);
  line.setAttribute("y2", y2);
  line.setAttribute("stroke", "#475569");
  line.setAttribute("stroke-width", "2");
  grupo.appendChild(line);
}

function ajustarZoom(delta) {
  svgScale = Math.max(0.3, Math.min(2.5, svgScale + delta));
  aplicarTransformSVG();
}

function centralizarSVG() {
  svgScale = 1;
  svgTranslate = { x: 0, y: 0 };
  aplicarTransformSVG();
}

function aplicarTransformSVG() {
  const g = document.getElementById("avl-viewport");
  if (g) g.setAttribute("transform", `translate(${svgTranslate.x}, ${svgTranslate.y}) scale(${svgScale})`);
}

function inicializarPanSVG() {
