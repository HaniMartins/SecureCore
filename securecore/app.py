from datetime import datetime
from flask import Flask, request, jsonify, render_template, Response
from securecore.cifra import processar_mensagem
from securecore.estruturas.hash_aberto import TabelaHashFiliais
from securecore.estruturas.heap import HeapMinimo
from securecore.estruturas.rubro_negra import ArvoreRubroNegra

app = Flask(__name__)
app.config["MAX_CONTENT_LENGTH"] = 1024 * 1024  # 1 MB

# Instâncias globais das estruturas obrigatórias
tabela_filiais = TabelaHashFiliais()
tabela_filiais.inserir("MATRIZ", ("Matriz Central", 2026))

fila_mensagens = HeapMinimo()
historico_rn = ArvoreRubroNegra()
proximo_id_historico = 1

TIPOS_OPERACAO = {"cifrar": "Cifragem", "decifrar": "Decifragem"}


# ---------------------------------------------------------------- erros
class ErroAPI(Exception):
    def __init__(self, mensagem: str, status: int = 400):
        super().__init__(mensagem)
        self.mensagem = mensagem
        self.status = status


def erro_json(mensagem: str, status: int = 400):
    return jsonify({"erro": mensagem}), status


@app.errorhandler(ErroAPI)
def _tratar_erro_api(e):
    return erro_json(e.mensagem, e.status)


@app.errorhandler(404)
def _nao_encontrado(_):
    return erro_json("Recurso não encontrado.", 404)


@app.errorhandler(405)
def _metodo_invalido(_):
    return erro_json("Método não permitido para esta rota.", 405)


@app.errorhandler(413)
def _arquivo_grande(_):
    return erro_json("Arquivo inválido: tamanho acima do limite de 1 MB.", 400)


@app.errorhandler(500)
def _erro_interno(_):
    return erro_json("Erro interno do servidor.", 500)


# ---------------------------------------------------------------- .bat
ESPECIAIS_BAT = "^&|<>"


def escapar_bat(texto: str) -> str:
    # Caracteres especiais do CMD: ^ & | < > são precedidos de ^; % vira %%
    saida = []
    for ch in texto:
        if ch in ESPECIAIS_BAT:
            saida.append("^" + ch)
        elif ch == "%":
            saida.append("%%")
        else:
            saida.append(ch)
    return "".join(saida)


def desescapar_bat(texto: str) -> str:
    saida = []
    i = 0
    while i < len(texto):
        ch = texto[i]
        prox = texto[i + 1] if i + 1 < len(texto) else ""
        if ch == "^" and prox and prox in ESPECIAIS_BAT:
            saida.append(prox)
            i += 2
        elif ch == "%" and prox == "%":
            saida.append("%")
            i += 2
        else:
            saida.append(ch)
            i += 1
    return "".join(saida)


# ---------------------------------------------------------------- validação
def _obter_json() -> dict:
    dados = request.get_json(silent=True)
    return dados if isinstance(dados, dict) else {}


def validar_operacao(dados: dict, prioridade_obrigatoria: bool = False):
    texto = dados.get("texto", "")
    modo = dados.get("modo", "")
    filial = dados.get("filial", "")
    prioridade = dados.get("prioridade")

    if not isinstance(texto, str) or len(texto) == 0:
        raise ErroAPI("A mensagem não pode estar vazia.")
    if modo not in ("cifrar", "decifrar"):
        raise ErroAPI("Modo inválido. Use 'cifrar' ou 'decifrar'.")
    if modo == "decifrar" and texto.strip() == "":
        raise ErroAPI("A mensagem não pode estar vazia.")
    if modo == "cifrar" and len(texto) > 100:
        raise ErroAPI("A mensagem deve ter no máximo 100 caracteres.")

    codigo = str(filial or "").strip().upper()
    if not codigo:
        raise ErroAPI("A filial deve ser informada.")
    if tabela_filiais.buscar(codigo) is None:
        raise ErroAPI(f"Filial '{codigo}' inexistente.", 404)

    if prioridade is None and not prioridade_obrigatoria:
        prioridade = 3
    if not isinstance(prioridade, int) or isinstance(prioridade, bool) or not (1 <= prioridade <= 5):
        raise ErroAPI("A prioridade deve ser um inteiro entre 1 e 5.")

    return texto, modo, codigo, prioridade


def _executar_e_registrar(texto: str, modo: str, codigo_filial: str, prioridade: int = 3):
    global proximo_id_historico
    codigo_filial = str(codigo_filial).strip().upper()
    filial = tabela_filiais.buscar(codigo_filial)
    if not filial:
        raise LookupError(f"Filial '{codigo_filial}' inexistente.")

    nome_filial, seed = filial
    resultado_cifra = processar_mensagem(texto, seed, modo)

    registro = {
        "id": proximo_id_historico,
        "data_hora": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        "modo": modo,
        "filial": codigo_filial,
        "filial_nome": nome_filial,
        "seed": seed,
        "prioridade": prioridade,
        "entrada": texto,
        "resultado": resultado_cifra["resultado"],
        "k_pre": resultado_cifra["k_pre"],
        "k_pos": resultado_cifra["k_pos"],
    }
    historico_rn.inserir(proximo_id_historico, registro)
    proximo_id_historico += 1

    return registro, resultado_cifra


# ---------------------------------------------------------------- página
@app.route("/", methods=["GET"])
def index():
    return render_template("index.html")


# ---------------------------------------------------------------- processar / simular
@app.route("/api/processar", methods=["POST"])
def api_processar():
    texto, modo, filial, prioridade = validar_operacao(_obter_json())
    try:
        registro, _ = _executar_e_registrar(texto, modo, filial, prioridade)
    except LookupError as e:
        return erro_json(str(e), 404)
    except ValueError as e:
        return erro_json(str(e), 400)

    return jsonify({
        "id": registro["id"],
        "resultado": registro["resultado"],
        "modo": registro["modo"],
        "filial": registro["filial"],
        "seed": registro["seed"],
        "data_hora": registro["data_hora"],
    }), 200


@app.route("/api/simular", methods=["POST"])
def api_simular():
    dados = _obter_json()
    texto, modo, filial, prioridade = validar_operacao(dados)
    gravar = dados.get("gravar", True)
    seed = tabela_filiais.buscar(filial)[1]

    try:
        if gravar:
            registro, res_cifra = _executar_e_registrar(texto, modo, filial, prioridade)
            reg_id = registro["id"]
            data_hora = registro["data_hora"]
        else:
            res_cifra = processar_mensagem(texto, seed, modo)
            reg_id = None
            data_hora = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    except LookupError as e:
        return erro_json(str(e), 404)
    except ValueError as e:
        return erro_json(str(e), 400)

    return jsonify({
        "id": reg_id,
        "data_hora": data_hora,
        "modo": modo,
        "filial": filial,
        "seed": seed,
        "resultado": res_cifra["resultado"],
        "k_pre": res_cifra["k_pre"],
        "k_pos": res_cifra["k_pos"],
        "passos": res_cifra["passos"],
        "arvore_final": res_cifra["arvore_final"],
    }), 200


# ---------------------------------------------------------------- filiais (hash)
@app.route("/api/filiais", methods=["GET", "POST"])
def api_filiais():
    if request.method == "GET":
        return jsonify({
            "filiais": tabela_filiais.listar_todos(),
            "tabela": tabela_filiais.estado_tabela(),
            "capacidade": tabela_filiais.capacidade,
            "fator_carga": round(tabela_filiais.fator_carga(), 3),
        }), 200

    dados = _obter_json()
    codigo = str(dados.get("codigo", "")).strip().upper()
    nome = str(dados.get("nome", "")).strip()
    seed = dados.get("seed")

    if not codigo or not nome:
        return erro_json("Código e nome da filial são obrigatórios.", 400)
    if len(codigo) > 15:
        return erro_json("O código da filial deve ter no máximo 15 caracteres.", 400)
    if not isinstance(seed, int) or isinstance(seed, bool) or not (1 <= seed <= 10006):
        return erro_json("A seed deve ser um número inteiro entre 1 e 10006.", 400)

    tabela_filiais.inserir(codigo, (nome, seed))
    return jsonify({
        "mensagem": f"Filial '{codigo}' salva com sucesso.",
        "filial": {"codigo": codigo, "nome": nome, "seed": seed},
    }), 201


@app.route("/api/filiais/<codigo>", methods=["GET", "DELETE"])
def api_filial_detalhe(codigo):
    cod = str(codigo).strip().upper()
    if request.method == "GET":
        filial = tabela_filiais.buscar(cod)
        if not filial:
            return erro_json(f"Filial '{cod}' não encontrada.", 404)
        return jsonify({"codigo": cod, "nome": filial[0], "seed": filial[1]}), 200

    if cod == "MATRIZ":
        return erro_json("A filial MATRIZ não pode ser removida.", 400)
    if not tabela_filiais.remover(cod):
        return erro_json(f"Filial '{cod}' não encontrada.", 404)
    return jsonify({"mensagem": f"Filial '{cod}' removida com sucesso."}), 200


# ---------------------------------------------------------------- fila (heap)
@app.route("/api/fila", methods=["GET", "POST"])
def api_fila():
    if request.method == "GET":
        return jsonify({
            "tamanho": len(fila_mensagens),
            "vetor": fila_mensagens.listar_vetor(),
        }), 200

    texto, modo, filial, prioridade = validar_operacao(_obter_json(), prioridade_obrigatoria=True)
    item = {
        "texto": texto,
        "modo": modo,
        "filial": filial,
        "prioridade": prioridade,
        "enfileirado_em": datetime.now().strftime("%H:%M:%S"),
    }
    fila_mensagens.inserir(prioridade, item)
    return jsonify({
        "mensagem": "Mensagem adicionada à fila de prioridade.",
        "tamanho": len(fila_mensagens),
        "vetor": fila_mensagens.listar_vetor(),
    }), 201


@app.route("/api/fila/processar", methods=["POST"])
def api_fila_processar():
    if len(fila_mensagens) == 0:
        return erro_json("A fila de mensagens está vazia.", 400)

    processar_todos = request.args.get("todos") == "1"
    processados = []

    while len(fila_mensagens) > 0:
        item = fila_mensagens.remover_topo()
        try:
            registro, _ = _executar_e_registrar(
                item["texto"], item["modo"], item["filial"], item["prioridade"]
            )
            processados.append(registro)
        except Exception as e:
            processados.append({"erro": str(e), "item": item})

        if not processar_todos:
            break

    return jsonify({
        "processados": processados,
        "restantes": len(fila_mensagens),
        "vetor": fila_mensagens.listar_vetor(),
    }), 200


# ---------------------------------------------------------------- histórico (rubro-negra)
@app.route("/api/historico", methods=["GET"])
def api_historico():
    de_param = request.args.get("de")
    ate_param = request.args.get("ate")

    try:
        de_id = int(de_param) if de_param not in (None, "") else None
        ate_id = int(ate_param) if ate_param not in (None, "") else None
    except ValueError:
        return erro_json("Os parâmetros 'de' e 'ate' devem ser números inteiros.", 400)

    if de_id is not None or ate_id is not None:
        registros = historico_rn.consultar_intervalo(de_id, ate_id)
    else:
        registros = historico_rn.em_ordem()

    return jsonify({"registros": registros, "total": len(registros)}), 200


@app.route("/api/historico/<int:reg_id>", methods=["GET"])
def api_historico_item(reg_id):
    registro = historico_rn.buscar(reg_id)
    if not registro:
        return erro_json(f"Registro {reg_id} não encontrado.", 404)
    return jsonify(registro), 200


# ---------------------------------------------------------------- exportar / importar
def _montar_txt(reg: dict) -> str:
    linhas = [
        "SecureCore Enterprise",
        f"Operação: {TIPOS_OPERACAO.get(reg['modo'], reg['modo'])}",
        f"Data/Hora: {reg['data_hora']}",
        f"Filial: {reg['filial']} ({reg['filial_nome']})",
        "Conteúdo:",
        reg["resultado"],
    ]
    return "\n".join(linhas) + "\n"


def _montar_bat(reg: dict) -> str:
    linhas = [
        "@echo off",
        "chcp 65001 >nul",
        "REM SecureCore Enterprise",
        "REM Operacao: " + escapar_bat(TIPOS_OPERACAO.get(reg["modo"], reg["modo"])),
        "REM Data/Hora: " + reg["data_hora"],
        "REM Filial: " + escapar_bat(str(reg["filial"])),
    ]
    for linha in reg["resultado"].split("\n"):
        linhas.append("echo(" + escapar_bat(linha.rstrip("\r")))
    return "\r\n".join(linhas) + "\r\n"


@app.route("/api/historico/<int:reg_id>/exportar", methods=["GET"])
def api_historico_exportar(reg_id):
    formato = (request.args.get("formato") or "txt").lower()
    if formato not in ("txt", "bat"):
        return erro_json("Formato inválido. Use 'txt' ou 'bat'.", 400)

    registro = historico_rn.buscar(reg_id)
    if not registro:
        return erro_json(f"Registro {reg_id} não encontrado.", 404)

    conteudo = _montar_txt(registro) if formato == "txt" else _montar_bat(registro)
    return Response(
        conteudo.encode("utf-8", "replace"),
        mimetype="text/plain; charset=utf-8",
        headers={"Content-Disposition": f'attachment; filename="securecore_{reg_id}.{formato}"'},
    )


def _extrair_texto_txt(conteudo: str) -> str:
    linhas = conteudo.splitlines()
    if "Conteúdo:" in linhas:
        linhas = linhas[linhas.index("Conteúdo:") + 1:]
    return "\n".join(linhas).strip("\r\n")


def _extrair_texto_bat(conteudo: str) -> str:
    saida = []
    achou = False
    for linha in conteudo.splitlines():
        baixa = linha.lower()
        if baixa.startswith("echo(") or baixa.startswith("echo.") or baixa.startswith("echo "):
            if baixa.strip() == "@echo off":
                continue
            achou = True
            saida.append(desescapar_bat(linha[5:]))
    if not achou:
        raise ValueError("Arquivo .bat inválido: nenhuma linha de conteúdo encontrada.")
    return "\n".join(saida).strip("\r\n")


@app.route("/api/importar", methods=["POST"])
def api_importar():
    arquivo = request.files.get("arquivo")
    if arquivo is None or not arquivo.filename:
        return erro_json("Nenhum arquivo enviado (campo 'arquivo').", 400)

    nome = arquivo.filename
    extensao = nome.rsplit(".", 1)[-1].lower() if "." in nome else ""
    if extensao not in ("txt", "bat"):
        return erro_json("Arquivo inválido. Envie um arquivo .txt ou .bat.", 400)

    bruto = arquivo.read()
    if b"\x00" in bruto:
        return erro_json("Arquivo inválido: o conteúdo não é texto.", 400)
    try:
        conteudo = bruto.decode("utf-8-sig")
    except UnicodeDecodeError:
        return erro_json("Arquivo inválido: use codificação UTF-8.", 400)

    try:
        texto = _extrair_texto_txt(conteudo) if extensao == "txt" else _extrair_texto_bat(conteudo)
    except ValueError as e:
        return erro_json(str(e), 400)

    if not texto.strip():
        return erro_json("Arquivo inválido: está vazio.", 400)

    return jsonify({"texto": texto, "arquivo": nome}), 200
