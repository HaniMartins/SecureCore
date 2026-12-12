class NoAVL:
    def __init__(self, chave, valor=None):
        self.chave = chave
        self.valor = valor
        self.esquerda = None
        self.direita = None
        self.altura = 1


def _altura(no):
    return no.altura if no else 0


def _fator_balanceamento(no):
    return _altura(no.esquerda) - _altura(no.direita) if no else 0


def _atualizar_altura(no):
    no.altura = 1 + max(_altura(no.esquerda), _altura(no.direita))


class ArvoreAVL:
    def __init__(self):
        self.raiz = None
        self.tamanho = 0
        self.ultima_rotacao = "Nenhuma"

    # ---------- rotações ----------
    def _rotacao_direita(self, y):
        x = y.esquerda
        y.esquerda = x.direita
        x.direita = y
        _atualizar_altura(y)
        _atualizar_altura(x)
        return x

    def _rotacao_esquerda(self, x):
        y = x.direita
        x.direita = y.esquerda
        y.esquerda = x
        _atualizar_altura(x)
        _atualizar_altura(y)
        return y

    # ---------- inserção ----------
    def inserir(self, chave: int, valor=None):
        self.ultima_rotacao = "Nenhuma"
        self.raiz = self._inserir(self.raiz, chave, valor)

    def _inserir(self, no, chave, valor):
        if no is None:
            self.tamanho += 1
            return NoAVL(chave, valor)

        if chave < no.chave:
            no.esquerda = self._inserir(no.esquerda, chave, valor)
        elif chave > no.chave:
            no.direita = self._inserir(no.direita, chave, valor)
        else:
            no.valor = valor
            return no

        _atualizar_altura(no)
        fb = _fator_balanceamento(no)

        if fb > 1:
            if chave < no.esquerda.chave:
                # Caso LL: rotação simples à direita
                self.ultima_rotacao = "LL (rotação simples à direita)"
                return self._rotacao_direita(no)
            # Caso LR: rotação dupla esquerda-direita
            self.ultima_rotacao = "LR (rotação dupla esquerda-direita)"
            no.esquerda = self._rotacao_esquerda(no.esquerda)
            return self._rotacao_direita(no)

        if fb < -1:
            if chave > no.direita.chave:
                # Caso RR: rotação simples à esquerda
                self.ultima_rotacao = "RR (rotação simples à esquerda)"
                return self._rotacao_esquerda(no)
            # Caso RL: rotação dupla direita-esquerda
            self.ultima_rotacao = "RL (rotação dupla direita-esquerda)"
            no.direita = self._rotacao_direita(no.direita)
            return self._rotacao_esquerda(no)

        return no

    # ---------- consulta ----------
    def buscar(self, chave: int):
        atual = self.raiz
        while atual is not None:
            if chave == atual.chave:
                return atual
            atual = atual.esquerda if chave < atual.chave else atual.direita
        return None

    def altura(self) -> int:
        return _altura(self.raiz)

    def __len__(self):
        return self.tamanho

    # ---------- percursos (listas de chaves) ----------
    def pre_ordem(self):
        resultado = []

        def _perc(no):
            if no is None:
                return
            resultado.append(no.chave)
            _perc(no.esquerda)
            _perc(no.direita)

        _perc(self.raiz)
        return resultado

    def em_ordem(self):
        resultado = []

        def _perc(no):
            if no is None:
                return
            _perc(no.esquerda)
            resultado.append(no.chave)
            _perc(no.direita)

        _perc(self.raiz)
        return resultado

    def pos_ordem(self):
        resultado = []

        def _perc(no):
            if no is None:
                return
            _perc(no.esquerda)
            _perc(no.direita)
            resultado.append(no.chave)

        _perc(self.raiz)
        return resultado

    # ---------- validação ----------
    def validar_balanceamento(self) -> bool:
        """Confere |fb| <= 1 em todos os nós, recalculando as alturas."""
        def _verificar(no):
            if no is None:
                return True, 0
            ok_e, h_e = _verificar(no.esquerda)
            ok_d, h_d = _verificar(no.direita)
            if not ok_e or not ok_d or abs(h_e - h_d) > 1:
                return False, 0
            return True, 1 + max(h_e, h_d)

        return _verificar(self.raiz)[0]

    # ---------- serialização para a interface ----------
    def to_dict(self):
        def _conv(no):
            if no is None:
                return None
            return {
                "chave": no.chave,
                "caractere": no.valor,
                "esquerda": _conv(no.esquerda),
                "direita": _conv(no.direita),
            }

        return _conv(self.raiz)
