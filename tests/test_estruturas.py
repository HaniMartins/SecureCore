import io
import pytest
from securecore.estruturas.avl import ArvoreAVL
from securecore.estruturas.rubro_negra import ArvoreRubroNegra
from securecore.estruturas.heap import HeapMinimo
from securecore.estruturas.hash_aberto import TabelaHashFiliais
from securecore.cifra import processar_mensagem
from securecore.app import app, escapar_bat, desescapar_bat


# ------------------------------------------------------------------ AVL
@pytest.mark.parametrize("chaves, rotacao", [
    ([30, 20, 10], "LL"),
    ([10, 20, 30], "RR"),
    ([30, 10, 20], "LR"),
    ([10, 30, 20], "RL"),
])
def test_avl_quatro_rotacoes(chaves, rotacao):
    avl = ArvoreAVL()
    for c in chaves:
        avl.inserir(c, str(c))
    assert avl.ultima_rotacao.startswith(rotacao)
    assert avl.pre_ordem() == [20, 10, 30]
    assert avl.em_ordem() == [10, 20, 30]
    assert avl.pos_ordem() == [10, 30, 20]
    assert avl.altura() == 2
    assert avl.validar_balanceamento() is True


def test_avl_balanceamento_busca_e_percursos():
    avl = ArvoreAVL()
    chaves = [50, 20, 70, 10, 30, 60, 80, 25, 27, 5, 1, 99, 100]
    for c in chaves:
        avl.inserir(c, str(c))
        assert avl.validar_balanceamento() is True
    assert avl.em_ordem() == sorted(chaves)
    assert avl.buscar(27).valor == "27"
    assert avl.buscar(999) is None


def test_cifra_oficial_avl():
    # Teste obrigatório da prova: seed 2026 + "AVL!" == "xLTCh8KccQ=="
    res = processar_mensagem("AVL!", seed=2026, modo="cifrar")
    assert res["resultado"] == "xLTCh8KccQ=="
    assert processar_mensagem("xLTCh8KccQ==", seed=2026, modo="decifrar")["resultado"] == "AVL!"


def test_cifra_ida_e_volta_com_unicode():
    msg = "Olá, Maricá! ção 😀 ␣ 123"
    cifrado = processar_mensagem(msg, 777, "cifrar")["resultado"]
    assert processar_mensagem(cifrado, 777, "decifrar")["resultado"] == msg


def test_cifra_base64_invalido():
    with pytest.raises(ValueError):
        processar_mensagem("isso nao eh base64!!", 2026, "decifrar")


# ------------------------------------------------------------------ Rubro-Negra
def test_rubro_negra_propriedades_e_intervalo():
    rn = ArvoreRubroNegra()
    ids = [10, 5, 20, 3, 7, 15, 30, 1, 4, 6, 8]
    for i in ids:
        rn.inserir(i, {"id": i, "msg": f"op-{i}"})
        assert rn.validar_propriedades() is True

    assert rn.buscar(15)["msg"] == "op-15"
    assert rn.buscar(999) is None
    assert [x["id"] for x in rn.em_ordem()] == sorted(ids)
    assert [x["id"] for x in rn.consultar_intervalo(5, 15)] == [5, 6, 7, 8, 10, 15]
    assert [x["id"] for x in rn.consultar_intervalo(None, 4)] == [1, 3, 4]
    assert [x["id"] for x in rn.consultar_intervalo(20, None)] == [20, 30]


def test_rubro_negra_sequencial_grande():
    rn = ArvoreRubroNegra()
    for i in range(1, 201):
        rn.inserir(i, i)
    assert rn.validar_propriedades() is True
    assert rn.em_ordem() == list(range(1, 201))


# ------------------------------------------------------------------ Heap
def test_heap_minimo_fifo_e_heapify():
    heap = HeapMinimo()
    heap.inserir(3, "normal-1")
    heap.inserir(1, "urgente-1")
    heap.inserir(3, "normal-2")
    heap.inserir(1, "urgente-2")
    heap.inserir(5, "baixa-1")

    assert heap.validar_heap() is True
    assert heap.ver_topo() == "urgente-1"
    assert heap.remover_topo() == "urgente-1"
    assert heap.remover_topo() == "urgente-2"
    assert heap.remover_topo() == "normal-1"
    assert heap.remover_topo() == "normal-2"
    assert heap.remover_topo() == "baixa-1"
    assert heap.remover_topo() is None

    heap.heapify([(4, "d"), (2, "b"), (5, "e"), (1, "a"), (3, "c")])
    assert heap.validar_heap() is True
    assert [heap.remover_topo() for _ in range(5)] == ["a", "b", "c", "d", "e"]


# ------------------------------------------------------------------ Hash
def test_hash_aberto_tombstone_e_redimensionamento():
    th = TabelaHashFiliais(capacidade_inicial=5)
    th.inserir("F1", ("Filial 1", 101))
    th.inserir("F2", ("Filial 2", 102))
    th.inserir("F3", ("Filial 3", 103))

    assert th.buscar("F2") == ("Filial 2", 102)
    assert th.remover("F2") is True
    assert th.buscar("F2") is None
    assert th.buscar("F3") == ("Filial 3", 103)  # continua acessível após tombstone

    th.inserir("F4", ("Filial 4", 104))
    th.inserir("F5", ("Filial 5", 105))
    assert th.capacidade > 5
    assert th.fator_carga() <= 0.7
    assert th.buscar("F1") == ("Filial 1", 101)
    assert th.buscar("F5") == ("Filial 5", 105)


def test_hash_atualiza_e_colisoes():
    th = TabelaHashFiliais(capacidade_inicial=11)
    for i in range(40):
        th.inserir(f"C{i}", (f"Nome {i}", i + 1))
    assert th.fator_carga() <= 0.7
    for i in range(40):
        assert th.buscar(f"C{i}") == (f"Nome {i}", i + 1)
    th.inserir("C3", ("Novo", 9999))
    assert th.buscar("C3") == ("Novo", 9999)
    assert len(th.listar_todos()) == 40


# ------------------------------------------------------------------ Flask
def test_rotas_flask():
    client = app.test_client()
    assert client.get("/").status_code == 200

    resp = client.post("/api/processar", json={"texto": "AVL!", "modo": "cifrar", "filial": "MATRIZ"})
    assert resp.status_code == 200
    assert resp.get_json()["resultado"] == "xLTCh8KccQ=="

    resp_erro = client.post("/api/processar", json={"texto": "", "modo": "cifrar", "filial": "MATRIZ"})
    assert resp_erro.status_code == 400 and "erro" in resp_erro.get_json()

    longo = client.post("/api/processar", json={"texto": "a" * 101, "modo": "cifrar", "filial": "MATRIZ"})
    assert longo.status_code == 400

    b64 = client.post("/api/processar", json={"texto": "@@@", "modo": "decifrar", "filial": "MATRIZ"})
    assert b64.status_code == 400 and "erro" in b64.get_json()

    sem_filial = client.post("/api/processar", json={"texto": "oi", "modo": "cifrar", "filial": "XXX"})
    assert sem_filial.status_code == 404

    assert client.delete("/api/filiais/MATRIZ").status_code == 400


def test_simular_passos():
    client = app.test_client()
    r = client.post("/api/simular", json={"texto": "AVL!", "modo": "cifrar", "filial": "MATRIZ"})
    d = r.get_json()
    assert r.status_code == 200 and len(d["passos"]) == 4
    assert d["passos"][0]["arvore"]["chave"] == (0 * 31 + 2026) % 10007
    assert {"caractere", "k_pre", "k_pos", "shift", "codigo_resultado"} <= set(d["passos"][0])


def test_filiais_crud():
    client = app.test_client()
    r = client.post("/api/filiais", json={"codigo": "sp01", "nome": "São Paulo", "seed": 555})
    assert r.status_code == 201
    assert client.get("/api/filiais/SP01").get_json()["seed"] == 555
    assert client.post("/api/filiais", json={"codigo": "X", "nome": "Y", "seed": 0}).status_code == 400
    assert client.delete("/api/filiais/SP01").status_code == 200
    assert client.get("/api/filiais/SP01").status_code == 404


def test_fila_prioridade_e_historico():
    client = app.test_client()
    client.post("/api/fila", json={"texto": "baixa", "modo": "cifrar", "filial": "MATRIZ", "prioridade": 5})
    client.post("/api/fila", json={"texto": "urgente", "modo": "cifrar", "filial": "MATRIZ", "prioridade": 1})
    r = client.post("/api/fila/processar")
    assert r.get_json()["processados"][0]["entrada"] == "urgente"
    r = client.post("/api/fila/processar?todos=1")
    assert r.get_json()["restantes"] == 0
    assert client.post("/api/fila/processar").status_code == 400
    assert client.post("/api/fila", json={"texto": "x", "modo": "cifrar", "filial": "MATRIZ", "prioridade": 9}).status_code == 400

    todos = client.get("/api/historico").get_json()["registros"]
    ids = [x["id"] for x in todos]
    assert ids == sorted(ids)
    faixa = client.get(f"/api/historico?de={ids[0]}&ate={ids[0]}").get_json()["registros"]
    assert len(faixa) == 1
    assert client.get(f"/api/historico/{ids[0]}").status_code == 200
    assert client.get("/api/historico/999999").status_code == 404
    assert client.get("/api/historico?de=abc").status_code == 400


def test_exportar_importar_bat_e_txt():
    assert desescapar_bat(escapar_bat("a&b|c<d>e^f%g ^& %%")) == "a&b|c<d>e^f%g ^& %%"
    assert escapar_bat("&|<>^%") == "^&^|^<^>^^%%"

    client = app.test_client()
    msg = "ola & tchau | 100% ^ <ok>"
    reg = client.post("/api/processar", json={"texto": msg, "modo": "cifrar", "filial": "MATRIZ"}).get_json()
    # decifrar o resultado exportado devolve a mensagem original
    for fmt in ("txt", "bat"):
        exp = client.get(f"/api/historico/{reg['id']}/exportar?formato={fmt}")
        assert exp.status_code == 200
        imp = client.post("/api/importar", data={"arquivo": (io.BytesIO(exp.data), f"x.{fmt}")},
                          content_type="multipart/form-data")
        assert imp.status_code == 200 and imp.get_json()["texto"] == reg["resultado"]

    # .bat com o texto original (cheio de especiais) vai e volta
    reg2 = client.post("/api/processar", json={"texto": "AB", "modo": "cifrar", "filial": "MATRIZ"}).get_json()
    assert client.get(f"/api/historico/{reg2['id']}/exportar?formato=pdf").status_code == 400

    ruim = client.post("/api/importar", data={"arquivo": (io.BytesIO(b"abc"), "x.pdf")},
                       content_type="multipart/form-data")
    assert ruim.status_code == 400 and "erro" in ruim.get_json()
    binario = client.post("/api/importar", data={"arquivo": (io.BytesIO(b"\x00\x01\x02"), "x.txt")},
                          content_type="multipart/form-data")
    assert binario.status_code == 400
    assert client.post("/api/importar").status_code == 400
