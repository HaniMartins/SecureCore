# SecureCore Enterprise

Sistema web desenvolvido em Python 3 com Flask 3 para cifragem e decifragem de mensagens corporativas entre filiais utilizando geração dinâmica de chaves via **Árvore AVL**, além de gerenciamento de fila de prioridade, cadastro de filiais e histórico auditável.

## Como Executar

1. Instale as dependências:
   ```bash
   pip install -r requirements.txt
   ```

2. Inicie o servidor Flask:
   ```bash
   python run.py
   ```

3. Acesse no navegador:
   `http://127.0.0.1:5000`

4. Para rodar os testes automatizados:
   ```bash
   pytest
   ```

## Estruturas de Dados Implementadas (do zero)

| Estrutura | Arquivo | Papel no Sistema | Complexidade (Tempo) |
| :--- | :--- | :--- | :--- |
| **Árvore AVL** | `securecore/estruturas/avl.py` | Gera as chaves da cifra $(i \times 31 + \text{seed}) \bmod 10007$ e percursos pré/pós-ordem. | Inserção e Busca: $O(\log n)$<br>Percursos: $O(n)$ |
| **Árvore Rubro-Negra** | `securecore/estruturas/rubro_negra.py` | Indexa o histórico de operações por ID sequencial e permite busca por intervalo. | Inserção e Busca: $O(\log n)$<br>Intervalo/Em-ordem: $O(n)$ |
| **Heap Binário Mínimo** | `securecore/estruturas/heap.py` | Fila de prioridade das mensagens (1 = urgente a 5 = mínima) com desempate FIFO. | Inserir e Remover Topo: $O(\log n)$<br>Ver Topo: $O(1)$ \| Heapify: $O(n)$ |
| **Tabela Hash sem Bucket** | `securecore/estruturas/hash_aberto.py` | Cadastro de filiais (`código -> (nome, seed)`) com sondagem linear, *tombstone* e resize ($\alpha > 0.7$). | Inserção, Busca e Remoção:<br>$O(1)$ médio / $O(n)$ pior caso |

## Rotas da API

- `GET /` — Interface web interativa com simulação passo a passo, SVG da AVL e painéis das estruturas.
- `POST /api/processar` — Cifra ou decifra uma mensagem e registra no histórico.
- `POST /api/simular` — Retorna o passo a passo completo da inserção na AVL e cálculo de `shift`.
- `GET, POST /api/filiais` — Lista todas as filiais (e o estado dos slots da hash) ou cadastra/atualiza uma filial.
- `GET, DELETE /api/filiais/<codigo>` — Consulta ou remove uma filial (exceto `MATRIZ`).
- `GET, POST /api/fila` — Lista o vetor do heap ou enfileira uma nova mensagem com prioridade.
- `POST /api/fila/processar` — Processa o topo da fila (ou toda a fila com `?todos=1`).
- `GET /api/historico` — Lista registros em ordem de ID (suporta filtro `?de=` e `?ate=`).
- `GET /api/historico/<id>` — Busca um registro específico pelo ID.
- `GET /api/historico/<id>/exportar?formato=txt|bat` — Exporta o resultado em `.txt` ou `.bat` (com escape CMD).
- `POST /api/importar` — Importa arquivo `.txt` ou `.bat` (desfazendo o escape) e devolve o texto.
