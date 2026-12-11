VERMELHO = True
PRETO = False


class NoRN:
    def __init__(self, chave, valor, cor=VERMELHO, esquerda=None, direita=None, pai=None):
        self.chave = chave
        self.valor = valor
        self.cor = cor
        self.esquerda = esquerda
        self.direita = direita
        self.pai = pai


class ArvoreRubroNegra:
    def __init__(self):
        self.NIL = NoRN(None, None, cor=PRETO)
        self.raiz = self.NIL

    def _rotacao_esquerda(self, x):
        y = x.direita
        x.direita = y.esquerda
        if y.esquerda != self.NIL:
            y.esquerda.pai = x
        y.pai = x.pai
        if x.pai == self.NIL:
            self.raiz = y
        elif x == x.pai.esquerda:
            x.pai.esquerda = y
        else:
            x.pai.direita = y
        y.esquerda = x
        x.pai = y

    def _rotacao_direita(self, y):
        x = y.esquerda
        y.esquerda = x.direita
        if x.direita != self.NIL:
            x.direita.pai = y
        x.pai = y.pai
        if y.pai == self.NIL:
            self.raiz = x
        elif y == y.pai.direita:
            y.pai.direita = x
        else:
            y.pai.esquerda = x
        x.direita = y
        y.pai = x

    def inserir(self, chave: int, valor):
        novo = NoRN(chave, valor, cor=VERMELHO, esquerda=self.NIL, direita=self.NIL, pai=self.NIL)
        y = self.NIL
        x = self.raiz

        while x != self.NIL:
            y = x
            if novo.chave < x.chave:
                x = x.esquerda
            elif novo.chave > x.chave:
                x = x.direita
            else:
                x.valor = valor
                return

        novo.pai = y
        if y == self.NIL:
            self.raiz = novo
        elif novo.chave < y.chave:
            y.esquerda = novo
        else:
            y.direita = novo

        self._corrigir_insercao(novo)

    def _corrigir_insercao(self, z):
        while z.pai.cor == VERMELHO:
            if z.pai == z.pai.pai.esquerda:
                tio = z.pai.pai.direita
                # Caso 1: tio vermelho -> recoloração
                if tio.cor == VERMELHO:
                    z.pai.cor = PRETO
                    tio.cor = PRETO
                    z.pai.pai.cor = VERMELHO
                    z = z.pai.pai
                else:
                    # Caso 2: z é filho à direita -> rotação esquerda
                    if z == z.pai.direita:
                        z = z.pai
                        self._rotacao_esquerda(z)
                    # Caso 3: z é filho à esquerda -> rotação direita
                    z.pai.cor = PRETO
                    z.pai.pai.cor = VERMELHO
                    self._rotacao_direita(z.pai.pai)
            else:
                tio = z.pai.pai.esquerda
                # Caso 1 (espelhado): tio vermelho
                if tio.cor == VERMELHO:
                    z.pai.cor = PRETO
                    tio.cor = PRETO
                    z.pai.pai.cor = VERMELHO
                    z = z.pai.pai
                else:
                    # Caso 2 (espelhado): z é filho à esquerda
                    if z == z.pai.esquerda:
                        z = z.pai
                        self._rotacao_direita(z)
                    # Caso 3 (espelhado): z é filho à direita
                    z.pai.cor = PRETO
                    z.pai.pai.cor = VERMELHO
                    self._rotacao_esquerda(z.pai.pai)

        self.raiz.cor = PRETO

    def buscar(self, chave: int):
        atual = self.raiz
        while atual != self.NIL:
            if chave == atual.chave:
                return atual.valor
            atual = atual.esquerda if chave < atual.chave else atual.direita
        return None

    def em_ordem(self):
        resultado = []
        def _perc(no):
            if no != self.NIL:
                _perc(no.esquerda)
                resultado.append(no.valor)
                _perc(no.direita)
        _perc(self.raiz)
        return resultado

    def consultar_intervalo(self, de_id: int = None, ate_id: int = None):
        resultado = []
        def _perc(no):
            if no == self.NIL:
                return
            if de_id is None or no.chave > de_id:
                _perc(no.esquerda)
            if (de_id is None or no.chave >= de_id) and (ate_id is None or no.chave <= ate_id):
                resultado.append(no.valor)
            if ate_id is None or no.chave < ate_id:
                _perc(no.direita)
        _perc(self.raiz)
        return resultado

    def validar_propriedades(self) -> bool:
        # 1. Todo nó é vermelho ou preto (garantido)
        # 2. Raiz é preta
        if self.raiz != self.NIL and self.raiz.cor != PRETO:
            return False
        # 3. Folhas NIL são pretas
        if self.NIL.cor != PRETO:
            return False

        # 4. Nenhum nó vermelho tem filho vermelho
        # 5. Todos os caminhos têm a mesma altura negra
        def _verificar(no):
            if no == self.NIL:
                return True, 1
            if no.cor == VERMELHO:
                if no.esquerda.cor == VERMELHO or no.direita.cor == VERMELHO:
                    return False, 0
            ok_esq, bh_esq = _verificar(no.esquerda)
            ok_dir, bh_dir = _verificar(no.direita)
            if not ok_esq or not ok_dir or bh_esq != bh_dir:
                return False, 0
            return True, bh_esq + (1 if no.cor == PRETO else 0)

        valido, _ = _verificar(self.raiz)
        return valido

