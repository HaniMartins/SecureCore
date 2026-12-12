from datetime import datetime
from flask import Flask, request, jsonify, render_template, Response
from securecore.cifra import processar_mensagem
from securecore.estruturas.hash_aberto import TabelaHashFiliais
from securecore.estruturas.heap import HeapMinimo
from securecore.estruturas.rubro_negra import ArvoreRubroNegra

app = Flask(__name__)

# Instâncias globais das estruturas obrigatórias
tabela_filiais = TabelaHashFiliais()
tabela_filiais.inserir("MATRIZ", ("Matriz Central", 2026))

fila_mensagens = HeapMinimo()
historico_rn = ArvoreRubroNegra()
proximo_id_historico = 1


def erro_json(mensagem: str, status: int = 400):
    return jsonify({"erro": mensagem}), status


def escapar_bat(texto: str) -> str:
    # Escapa caracteres especiais do Windows CMD: ^ deve ser o primeiro para não duplicar
    especiais = ["^", "&", "|", "<", ">", "%"]
    res = texto
    for ch in especiais:
        if ch == "%":
            res = res.replace("%", "%%")
        else:
            res = res.replace(ch, f"^{ch}")
    return res


def desescapar_bat(texto: str) -> str:
    res = texto.replace("%%", "%")
    for ch in ["&", "|", "<", ">", "^"]:
        res = res.replace(f"^{ch}", ch)
    return res


def _executar_e_registrar(texto: str, modo: str, codigo_filial: str, prioridade: int = 3):
    codigo_filial = str(codigo_filial).strip().upper()
    filial = tabela_filiais.buscar(codigo_filial)
    if not filial:
        raise LookupError(f"Filial '{codigo_filial}' inexistente.")

    nome_filial, seed = filial
    resultado_cifra = processar_mensagem(texto, seed, modo)

    global proximo_id_historico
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
        "k_pos": resultado_cifra["k_pos"]
    }
    historico_rn.inserir(proximo_id_historico, registro)
    proximo_id_historico += 1

    return registro, resultado_cifra


@app.route("/", methods=["GET"])
def index():
    return render_template("index.html")


@app.route("/api/processar", methods=["POST"])
def api_processar():
    dados = request.get_json(silent=True) or {}
    texto = dados.get("texto", "")
    modo = dados.get("modo", "")
    filial = dados.get("filial", "")

    if not isinstance(texto, str) or len(texto) == 0:
        return erro_json("A mensagem não pode estar vazia.", 400)
    if modo == "cifrar" and len(texto) > 100:
        return erro_json("A mensagem deve ter no máximo 100 caracteres.", 400)
    if not filial:
        return erro_json("A filial deve ser informada.", 400)

    try:
        registro, _ = _executar_e_registrar(texto, modo, filial)
        return jsonify({
            "id": registro["id"],
            "resultado": registro["resultado"],
            "modo": registro["modo"],
            "filial": registro["filial"],
            "seed": registro["seed"],
            "data_hora": registro["data_hora"]
        }), 200
    except LookupError as e:
        return erro_json(str(e), 404)
    except ValueError as e:
        return erro_json(str(e), 400)


@app.route("/api/simular", methods=["POST"])
def api_simular():
    dados = request.get_json(silent=True) or {}
    texto = dados.get("texto", "")
    modo = dados.get("modo", "")
    filial = dados.get("filial", "")
    gravar = dados.get("gravar", True)

    if not isinstance(texto, str) or len(texto) == 0:
        return erro_json("A mensagem não pode estar vazia.", 400)
    if modo == "cifrar" and len(texto) > 100:
        return erro_json("A mensagem deve ter no máximo 100 caracteres.", 400)
    if not filial:
        return erro_json("A filial deve ser informada.", 400)

    codigo_filial = str(filial).strip().upper()
    dados_filial = tabela_filiais.buscar(codigo_filial)
    if not dados_filial:
        return erro_json(f"Filial '{codigo_filial}' inexistente.", 404)

    try:
        if gravar:
            registro, res_cifra = _executar_e_registrar(texto, modo, codigo_filial)
            reg_id = registro["id"]
            data_hora = registro["data_hora"]
        else:
            res_cifra = processar_mensagem(texto, dados_filial[1], modo)
            reg_id = None
            data_hora = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

        return jsonify({
            "id": reg_id,
            "data_hora": data_hora,
            "modo": modo,
            "filial": codigo_filial,
            "seed": dados_filial[1],
            "resultado": res_cifra["resultado"],
            "k_pre": res_cifra["k_pre"],
            "k_pos": res_cifra["k_pos"],
            "passos": res_cifra["passos"],
            "arvore_final": res_cifra["arvore_final"]
        }), 200
    except ValueError as e:
        return erro_json(str(e), 400)


@app.route("/api/filiais", methods=["GET", "POST"])
def api_filiais():
    if request.method == "GET":
        return jsonify({
            "filiais": tabela_filiais.listar_todos(),
            "tabela": tabela_filiais.estado_tabela(),
            "capacidade": tabela_filiais.capacidade,
            "fator_carga": round(tabela_filiais.fator_carga(), 3)
        }), 200

    dados = request.get_json(silent=True) or {}
    codigo = str(dados.get("codigo", "")).strip().upper()
    nome = str(dados.get("nome", "")).strip()
    seed = dados.get("seed")

    if not codigo or not nome:
        return erro_json("Código e nome da filial são obrigatórios.", 400)
    if not isinstance(seed, int) or isinstance(seed, bool) or not (1 <= seed <= 10006):
        return erro_json("A seed deve ser um número inteiro entre 1 e 10006.", 400)

    tabela_filiais.inserir(codigo, (nome, seed))
    return jsonify({
        "mensagem": f"Filial '{codigo}' salva com sucesso.",
        "filial": {"codigo": codigo, "nome": nome, "seed": seed}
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

    removida = tabela_filiais.remover(cod)
    if not removida:
        return erro_json(f"Filial '{cod}' não encontrada.", 404)
    return jsonify({"mensagem": f"Filial '{cod}' removida com sucesso."}), 200


@app.route("/api/fila", methods=["GET", "POST"])
def api_fila():
    if request.method == "GET":
        return jsonify({
            "tamanho": len(fila_mensagens),
            "vetor": fila_mensagens.listar_vetor()
        }), 200

    dados = request.get_json(silent=True) or {}
    texto = dados.get("texto", "")
    modo = dados.get("modo", "")
    filial = str(dados.get("filial", "")).strip().upper()
    prioridade = dados.get("prioridade")

    if not isinstance(texto, str) or len(texto) == 0:
        return erro_json("A mensagem não pode estar vazia.", 400)
    if modo == "cifrar" and len(texto) > 100:
        return erro_json("A mensagem deve ter no máximo 100 caracteres.", 400)
    if modo not in ("cifrar", "decifrar"):
        return erro_json("Modo inválido. Use 'cifrar' ou 'decifrar'.", 400)
    if not filial or not tabela_filiais.buscar(filial):
        return erro_json(f"Filial '{filial}' inexistente.", 404)
    if not isinstance(prioridade, int) or isinstance(prioridade, bool) or not (1 <= prioridade <= 5):
        return erro_json("A prioridade deve ser um inteiro entre 1 e 5.", 400)

    item = {
        "texto": texto,
        "modo": modo,
        "filial": filial,
        "prioridade": prioridade,
        "enfileirado_em": datetime.now().strftime("%H:%M:%S")
    }
    fila_mensagens.inserir(prioridade, item)
    return jsonify({
        "mensagem": "Mensagem adicionada à fila de prioridade.",
        "tamanho": len(fila_mensagens),
        "vetor": fila_mensagens.listar_vetor()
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
        "vetor": fila_mensagens.listar_vetor()
    }), 200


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
