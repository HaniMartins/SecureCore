class HeapMinimo:
    def __init__(self):
        self.dados = []  # lista de tuplas: (prioridade, seq_fifo, item)
        self._contador = 0

    def __len__(self):
        return len(self.dados)

    def _menor(self, i: int, j: int) -> bool:
        # Compara por prioridade; se empatar, menor seq_fifo vence (FIFO)
        if self.dados[i][0] != self.dados[j][0]:
            return self.dados[i][0] < self.dados[j][0]
        return self.dados[i][1] < self.dados[j][1]

    def _subir(self, idx: int):
        while idx > 0:
            pai = (idx - 1) // 2
            if self._menor(idx, pai):
                self.dados[idx], self.dados[pai] = self.dados[pai], self.dados[idx]
                idx = pai
            else:
                break

    def _descer(self, idx: int):
        n = len(self.dados)
        while True:
            menor = idx
            esq = 2 * idx + 1
            dire = 2 * idx + 2

            if esq < n and self._menor(esq, menor):
                menor = esq
            if dire < n and self._menor(dire, menor):
                menor = dire

            if menor != idx:
                self.dados[idx], self.dados[menor] = self.dados[menor], self.dados[idx]
                idx = menor
            else:
                break

    def inserir(self, prioridade: int, item):
        self._contador += 1
        self.dados.append((prioridade, self._contador, item))
        self._subir(len(self.dados) - 1)

    def ver_topo(self):
        return self.dados[0][2] if self.dados else None

    def remover_topo(self):
        if not self.dados:
            return None
        topo = self.dados[0][2]
        ultimo = self.dados.pop()
        if self.dados:
            self.dados[0] = ultimo
            self._descer(0)
        return topo

    def heapify(self, lista_prioridade_item):
        # Construção O(n) a partir de lista de (prioridade, item)
        self.dados = []
        for prioridade, item in lista_prioridade_item:
            self._contador += 1
            self.dados.append((prioridade, self._contador, item))

        for i in range((len(self.dados) // 2) - 1, -1, -1):
            self._descer(i)

    def validar_heap(self) -> bool:
        n = len(self.dados)
        for i in range(n):
            esq = 2 * i + 1
            dire = 2 * i + 2
            if esq < n and self._menor(esq, i):
                return False
            if dire < n and self._menor(dire, i):
                return False
        return True

    def listar_vetor(self):
        return [
            {
                "indice": i,
                "prioridade": p,
                "ordem_chegada": seq,
                "item": item
            }
            for i, (p, seq, item) in enumerate(self.dados)
        ]


