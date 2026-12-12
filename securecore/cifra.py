import base64
import binascii

from securecore.estruturas.avl import ArvoreAVL

MOD_CHAVE = 10007
MOD_UNICODE = 1114112
MAX_CARACTERES = 100


def gerar_chave(i: int, seed: int) -> int:
    return (i * 31 + seed) % MOD_CHAVE


def _decodificar_base64(texto) -> str:
    if not isinstance(texto, str):
        raise ValueError("O texto cifrado deve ser uma string Base64.")
    limpo = "".join(texto.split())
    if not limpo:
        raise ValueError("A mensagem não pode estar vazia.")
    try:
        bruto = base64.b64decode(limpo, validate=True)
        return bruto.decode("utf-8", "surrogatepass")
    except (binascii.Error, UnicodeError, ValueError):
        raise ValueError("Base64 inválido ou corrompido.")


def processar_mensagem(texto: str, seed: int, modo: str) -> dict:
    if modo not in ("cifrar", "decifrar"):
        raise ValueError("Modo inválido. Use 'cifrar' ou 'decifrar'.")
    if not isinstance(seed, int) or isinstance(seed, bool) or not (1 <= seed <= 10006):
        raise ValueError("A seed deve ser um número inteiro entre 1 e 10006.")
    if not isinstance(texto, str):
        raise ValueError("A mensagem deve ser um texto.")

    entrada = texto if modo == "cifrar" else _decodificar_base64(texto)
    n = len(entrada)
    if n == 0:
        raise ValueError("A mensagem não pode estar vazia.")
    if n > MAX_CARACTERES:
        raise ValueError(f"A mensagem deve ter no máximo {MAX_CARACTERES} caracteres.")

    # 1) Insere as chaves (i*31 + seed) mod 10007 na AVL, guardando cada estado
    arvore = ArvoreAVL()
    fotos = []
    chaves = []
    for i, ch in enumerate(entrada):
        chave = gerar_chave(i, seed)
        chaves.append(chave)
        arvore.inserir(chave, ch)
        fotos.append({
            "rotacao": arvore.ultima_rotacao,
            "arvore": arvore.to_dict(),
            "pre_ordem": arvore.pre_ordem(),
            "em_ordem": arvore.em_ordem(),
        })

    # 2) Percursos da árvore FINAL
    k_pre = arvore.pre_ordem()
    k_pos = arvore.pos_ordem()

    # 3) shift e caractere resultante
    passos = []
    saida = []
    for i, ch in enumerate(entrada):
        shift = (k_pre[i] + k_pos[i]) % 256
        cod = ord(ch)
        if modo == "cifrar":
            novo = (cod + shift) % MOD_UNICODE
        else:
            novo = (cod - shift) % MOD_UNICODE
        ch_res = chr(novo)
        saida.append(ch_res)
        passos.append({
            "indice": i,
            "caractere": ch,
            "codigo_entrada": cod,
            "chave_inserida": chaves[i],
            "rotacao": fotos[i]["rotacao"],
            "k_pre": k_pre[i],
            "k_pos": k_pos[i],
            "shift": shift,
            "codigo_resultado": novo,
            "caractere_resultado": ch_res,
            "pre_ordem": fotos[i]["pre_ordem"],
            "em_ordem": fotos[i]["em_ordem"],
            "arvore": fotos[i]["arvore"],
        })

    texto_saida = "".join(saida)
    if modo == "cifrar":
        # 4) UTF-8 e depois Base64
        resultado = base64.b64encode(texto_saida.encode("utf-8", "surrogatepass")).decode("ascii")
    else:
        resultado = texto_saida

    return {
        "resultado": resultado,
        "k_pre": k_pre,
        "k_pos": k_pos,
        "passos": passos,
        "arvore_final": arvore.to_dict(),
    }
