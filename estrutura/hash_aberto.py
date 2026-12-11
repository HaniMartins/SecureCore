class _Tombstone:
    pass


TOMBSTONE = _Tombstone()


class TabelaHashFiliais:
    def __init__(self, capacidade_inicial=11):
        self.capacidade = capacidade_inicial
        self.tabela = [None] * self.capacidade
        self.tamanho = 0  # elementos ativos
        self.ocupados = 0  # ativos + tombstones

    def _hash(self, chave: str) -> int:
        # Hash polinomial determinístico (base 31) sem usar hash() nativo
        h = 0
        for ch in str(chave):
            h = (h * 31 + ord(ch)) % self.capacidade
        return h

    def fator_carga(self) -> float:
        return self.ocupados / self.capacidade

    def _redimensionar(self):
        antiga = self.tabela
        self.capacidade = self.capacidade * 2 + 1
        self.tabela = [None] * self.capacidade
        self.tamanho = 0
        self.ocupados = 0

        for item in antiga:
            if item is not None and item is not TOMBSTONE:
                self.inserir(item[0], item[1])

    def inserir(self, codigo: str, dados: tuple):
        # dados = (nome, seed)
        if (self.ocupados + 1) / self.capacidade > 0.7:
            self._redimensionar()

        idx = self._hash(codigo)
        primeiro_tombstone = -1

        for i in range(self.capacidade):
            pos = (idx + i) % self.capacidade
            slot = self.tabela[pos]

            if slot is None:
                alvo = primeiro_tombstone if primeiro_tombstone != -1 else pos
                self.tabela[alvo] = (codigo, dados)
                self.tamanho += 1
                if primeiro_tombstone == -1:
                    self.ocupados += 1
                return
            elif slot is TOMBSTONE:
                if primeiro_tombstone == -1:
                    primeiro_tombstone = pos
            elif slot[0] == codigo:
                self.tabela[pos] = (codigo, dados)
                return

    def buscar(self, codigo: str):
        idx = self._hash(codigo)
        for i in range(self.capacidade):
            pos = (idx + i) % self.capacidade
            slot = self.tabela[pos]
            if slot is None:
                return None
            if slot is not TOMBSTONE and slot[0] == codigo:
                return slot[1]
        return None

    def remover(self, codigo: str) -> bool:
        idx = self._hash(codigo)
        for i in range(self.capacidade):
            pos = (idx + i) % self.capacidade
            slot = self.tabela[pos]
            if slot is None:
                return False
            if slot is not TOMBSTONE and slot[0] == codigo:
                self.tabela[pos] = TOMBSTONE
                self.tamanho -= 1
                return True
        return False

    def listar_todos(self):
        ativos = []
        for slot in self.tabela:
            if slot is not None and slot is not TOMBSTONE:
                ativos.append({
                    "codigo": slot[0],
                    "nome": slot[1][0],
                    "seed": slot[1][1]
                })
        return ativos

    def estado_tabela(self):
        slots = []
        for i, slot in enumerate(self.tabela):
            if slot is None:
                slots.append({"indice": i, "estado": "vazia", "codigo": None, "nome": None, "seed": None})
            elif slot is TOMBSTONE:
                slots.append({"indice": i, "estado": "removida", "codigo": None, "nome": None, "seed": None})
            else:
                slots.append({
                    "indice": i,
                    "estado": "ocupada",
                    "codigo": slot[0],
                    "nome": slot[1][0],
                    "seed": slot[1][1]
                })
        return slots


