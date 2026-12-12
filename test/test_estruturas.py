import pytest
from securecore.estruturas.avl import ArvoreAVL
from securecore.estruturas.rubro_negra import ArvoreRubroNegra
from securecore.estruturas.heap import HeapMinimo
from securecore.estruturas.hash_aberto import TabelaHashFiliais
from securecore.cifra import processar_mensagem
from securecore.app import app


def test_avl_rotacoes_e_balanceamento():
    # Testa os 4 casos: LL, RR, LR, RL
    for chaves in [,        # LL,        # RR,        # LR,        # RL
        [50, 20, 70, 10, 30, 60, 80, 25, 27]
    ]:
        avl = ArvoreAVL()
        for c in chaves:
            avl.inserir(c, str(c))
            assert avl.validar_balanceamento() is True
        assert avl.em_ordem() == sorted(chaves)


def test_cifra_oficial_avl():
    # Teste obrigatório da prova: seed 2026 + "AVL!" == "xLTCh8KccQ=="
    res_cifrar = processar_mensagem("AVL!", seed=2026, modo="cifrar")
    assert res_cifrar["resultado"] == "xLTCh8KccQ=="

    res_decifrar = processar_mensagem("xLTCh8KccQ==", seed=2026, modo="decifrar")
    assert res_decifrar["resultado"] == "AVL!"


def test_rubro_negra_propriedades_e_intervalo():
    rn = ArvoreRubroNegra()
    ids = [10, 5, 20, 3, 7, 15, 30, 1, 4, 6, 8]
    for i in ids:
        rn.inserir(i, {"id": i, "msg": f"op-{i}"})
        assert rn.validar_propriedades() is True

    assert rn.buscar(15)["msg"] == "op-15"
    assert rn.buscar(999) is None

    em_ordem = [item["id"] for item in rn.em_ordem()]
    assert em_ordem == sorted(ids)

    intervalo = [item["id"] for item in rn.consultar_intervalo(5, 15)]
    assert intervalo == [5, 6, 7, 8, 10, 15]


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

    # Testa heapify O(n)
    heap.heapify([(4, "d"), (2, "b"), (5, "e"), (1, "a"), (3, "c")])
    assert heap.validar_heap() is True
    assert heap.remover_topo() == "a"


def test_hash_aberto_tombstone_e_redimensionamento():
    th = TabelaHashFiliais(capacidade_inicial=5)
    th.inserir("F1", ("Filial 1", 101))
    th.inserir("F2", ("Filial 2", 102))
    th.inserir("F3", ("Filial 3", 103))

    assert th.buscar("F2") == ("Filial 2", 102)
    assert th.remover("F2") is True
    assert th.buscar("F2") is None
    # F3 continua acessível mesmo após tombstone em F2
    assert th.buscar("F3") == ("Filial 3", 103)

    # Força redimensionamento (carga > 0.7)
    th.inserir("F4", ("Filial 4", 104))
    th.inserir("F5", ("Filial 5", 105))
    assert th.capacidade > 5
    assert th.buscar("F1") == ("Filial 1", 101)
    assert th.buscar("F5") == ("Filial 5", 105)


def test_rotas_flask():
    client = app.test_client()

    # Cifrar via API
    resp = client.post("/api/processar", json={"texto": "AVL!", "modo": "cifrar", "filial": "MATRIZ"})
    assert resp.status_code == 200
    assert resp.get_json()["resultado"] == "xLTCh8KccQ=="

    # Erro entrada vazia
    resp_erro = client.post("/api/processar", json={"texto": "", "modo": "cifrar", "filial": "MATRIZ"})
    assert resp_erro.status_code == 400
    assert "erro" in resp_erro.get_json()

    # Não permite remover MATRIZ
    resp_del = client.delete("/api/filiais/MATRIZ")
    assert resp_del.status_code == 400
