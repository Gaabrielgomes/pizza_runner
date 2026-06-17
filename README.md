cat > /home/claude/pizza-runner/README.md << 'EOF'
# 🍕 Pizza Runner

Jogo de aventura/exploração desenvolvido em **Python + Pygame** para a disciplina de Algoritmos e Estruturas de Dados.

Você é um entregador de pizza em bicicleta. O jogo calcula automaticamente a **rota ótima** entre todos os pontos de entrega usando o *Travelling Salesman Problem* e exibe o caminho no mapa. Os cães da vizinhança usam **A\*** para te perseguir pelas ruas. Se um cão te alcançar, é *game over* — mas enquanto isso não acontece, o jogo é **infinito**: cada wave completa gera um novo conjunto de entregas com pontuação crescente.

---

## 🚀 Como rodar

### Pré-requisitos

- Python 3.10+
- PostgreSQL (opcional — o jogo roda em modo guest sem ele)

### Instalação

```bash
git clone <url-do-repositorio>
cd pizza-runner
pip install -r requirements.txt
python main.py
```

### Configuração do banco de dados (opcional)

```bash
# 1. Crie o banco no PostgreSQL
createdb pizza_runner

# 2. Configure as credenciais
cp .env.example .env
# edite .env com seu usuário/senha do PostgreSQL

# 3. As tabelas são criadas automaticamente ao rodar o jogo
python main.py
```

Se o banco não estiver configurado, o jogo funciona normalmente em **modo guest** (scores não são salvos).

---

## 🎮 Controles

| Tecla | Ação |
|---|---|
| `WASD` ou `↑↓←→` | Mover o entregador |
| `1` | Usar Energy Drink ⚡ — velocidade dobrada por 5s |
| `2` | Usar Dog Repellent 🐾 — atordoa cães próximos por 8s |
| `3` | Usar Pizza Shield 🛡 — invencibilidade por 4s |
| `ESC` | Pausar / Retomar |
| `R` (pausado) | Reiniciar |
| `Q` (pausado / game over) | Menu principal |
| `L` (menu) | Trocar de usuário |

---

## 🕹️ Mecânicas

- **Rota GPS dinâmica** — a rota ótima é traçada no mapa ao iniciar. Se você sair do caminho, o sistema aguarda 1,2 segundos e recalcula automaticamente (como um GPS), sem travar o jogo.
- **Jogo infinito por waves** — entregar todos os pedidos de uma wave gera uma nova imediatamente. O bônus de wave cresce a cada rodada.
- **Game over por contato** — um único toque de cão encerra a partida.
- **Itens coletáveis** — consumíveis (boost, repelente, escudo) e permanentes (tênis, bicicleta, mochila) espalhados pelo mapa.
- **Mapa procedural** — o layout das ruas muda a cada partida.

---

## 🧠 Algoritmos implementados

### 1. Travelling Salesman Problem (TSP) — `src/tsp.py`

**Papel no jogo:** calcula a menor rota que passa por todos os pontos de entrega partindo da pizzaria, e a exibe como linha dourada no mapa. Quando o jogador sai da rota, o TSP é recalculado em background a partir da posição atual.

| Condição | Algoritmo | Complexidade |
|---|---|---|
| n ≤ 15 pontos | **Held-Karp** — solução exata por programação dinâmica | O(n² · 2ⁿ) |
| n > 15 pontos | **Nearest Neighbour + 2-opt** — heurística de melhoria iterativa | O(n²) |

A **matriz de distâncias** passada ao TSP usa distâncias reais de caminhada (número de passos A\*), não distância euclidiana — garantindo que a rota otimizada reflita o trajeto real pelas ruas.

**Por que Held-Karp?** Para o tamanho típico de uma wave (6 entregas = 7 nós), o Held-Karp é viável e garante a solução exata. Para n > 15, o custo exponencial inviabilizaria o cálculo em tempo real, e o 2-opt entrega uma boa aproximação em tempo polinomial.

---

### 2. A\* (A-Star) — `src/astar.py`

**Papel no jogo:** dois usos distintos.
1. **Pathfinding dos cães** — cada cão recalcula seu caminho até o jogador a cada 200ms usando A\* no grid de ruas.
2. **Construção da rota TSP** — o A\* é chamado uma vez por par de pontos `(i, j)` com `i < j` para medir a distância real entre eles. O caminho reverso `j → i` é simplesmente `path[::-1]` do cache — **zero chamadas redundantes**.

**Implementação otimizada:**
- Grid achatado em `list[int]` (row-major) para índice em O(1) sem alocação de tupla por vizinho
- `g_score` como `list[float]` de tamanho `rows×cols` — lookup O(1) sem hash
- Lazy deletion no heap: entradas obsoletas são descartadas pela comparação com `g_score`
- Grid de walkability compartilhado entre todos os cães (`DogPack` cria uma única instância)
- Timers de recálculo escalonados — nenhum par de cães recalcula no mesmo frame

**Heurística:** distância de Manhattan — admissível para movimento em 4 direções, garante otimalidade.  
**Complexidade:** O(E log V)

**Por que A\* e não BFS?** O BFS explora radialmente sem direcionamento. O A\* prioriza nós mais próximos do objetivo via heurística, reduzindo drasticamente os nós explorados — crítico com 6 agentes recalculando em paralelo.

---

### 3. Rerouting GPS — `src/delivery.py`

**Papel no jogo:** detecta quando o jogador se afasta mais de 80px da linha tracejada e, após uma janela de graça de 1,2s (para desvios intencionais curtos), dispara um recálculo da rota em **thread de background** sem travar o frame.

O rerouting recalcula apenas os trechos restantes — não reordena as entregas, apenas refaz os caminhos A\* até elas a partir da posição atual. Inclui cooldown de 3s para evitar recálculos em cascata.

---

## 📦 Sistema de Inventário — `src/inventory.py`

Estrutura de dados própria com as operações:

| Operação | Método | Descrição |
|---|---|---|
| Adicionar | `add(item_id, qty)` | Incrementa quantidade |
| Remover | `remove(item_id, qty)` | Decrementa; retorna `False` se insuficiente |
| Consultar | `query(item_id)` | Retorna quantidade atual |
| Verificar | `has(item_id)` | `True` se quantidade ≥ 1 |
| Aplicar bônus | `apply_permanents(stats)` | Aplica bônus de permanentes ao dict de stats |

**Consumíveis:** Energy Drink ⚡, Dog Repellent 🐾, Pizza Shield 🛡  
**Permanentes:** Fast Sneakers 👟 (+velocidade), Better Bike 🚲 (+velocidade, +manobrabilidade), Cargo Bag 🎒 (+slots)

---

## 🗄️ Banco de dados — `src/database.py`

PostgreSQL com schema criado automaticamente no primeiro run.

| Tabela | Colunas |
|---|---|
| `users` | `id`, `username`, `password_hash` (PBKDF2-SHA256), `created_at` |
| `game_scores` | `id`, `user_id`, `score`, `time_seconds`, `created_at` |

Operações disponíveis: `register`, `login`, `save_score`, `best_score`, `best_time`, `leaderboard`, `user_history`.

---

## 🗂️ Estrutura do projeto

```
pizza-runner/
├── main.py               # Entry point
├── requirements.txt      # pygame, psycopg2-binary
├── .env          	  # Variáveis para acesso ao banco
├── README.md
└── src/
    ├── astar.py          # A* pathfinding (flat-array optimizado)
    ├── tsp.py            # Held-Karp + Nearest Neighbour + 2-opt
    ├── delivery.py       # Waves infinitas + TSP + rerouting GPS
    ├── dog.py            # Cães: PATROL / CHASE / STUNNED / FLEE + DogPack
    ├── player.py         # Entregador — movimento, efeitos, game over
    ├── inventory.py      # Estrutura de dados do inventário
    ├── items.py          # Registro de itens (consumíveis e permanentes)
    ├── map.py            # CityMap procedural + Camera scrolling
    ├── world_items.py    # Pickups no mapa
    ├── sprites.py        # Sprites vetoriais: bicicleta e cão emoji
    ├── fonts.py          # Cache global de fontes (carregadas uma vez)
    ├── hud.py            # HUD: score, timer, inventário, bússola
    ├── screens.py        # Menu, pause, game over
    ├── game.py           # Loop principal e máquina de estados
    ├── auth_screen.py    # Tela de login / cadastro
    └── database.py       # Conexão e operações PostgreSQL
```

---

## 📋 Issues do projeto

| # | Título | Labels | Status |
|---|---|---|---|
| 1 | Implementar TSP para cálculo da rota ótima de entregas | `algoritmo` | ✅ |
| 2 | Implementar A\* para pathfinding dos cães e construção de rotas | `algoritmo` | ✅ |
| 3 | Implementar estrutura de dados do inventário | `inventário` | ✅ |
| 4 | Mecânica de coleta de itens no mundo | `gameplay` | ✅ |
| 5 | Mapa de cidade procedural com sistema de movimento | `mapa` | ✅ |
| 6 | Sistema de waves infinitas com game over por contato | `gameplay` | ✅ |
| 7 | Rerouting GPS dinâmico ao sair da rota | `algoritmo` `gameplay` | ✅ |
| 8 | Cadastro e login de usuários com PostgreSQL | `banco` | ✅ |
| 9 | Sprites visuais: bicicleta vetorial e cão emoji | `visual` | ✅ |
| 10 | Otimização de performance: cache de fontes, A\* flat-array | `performance` | ✅ |
| 11 | README e documentação algorítmica | `documentação` | ✅ |
EOF