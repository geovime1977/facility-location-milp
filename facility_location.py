"""
MILP — Capacitated Facility Location Problem (CFLP)
Caso 3: Abrir até 3 centros de distribuição no Brasil.
Minimizar: custos fixos de abertura + custos de transporte às zonas de demanda.
Solver: PuLP + CBC
"""

import pulp
from math import radians, sin, cos, sqrt, atan2

# ═══════════════════════════════════════════════════════
# 1. DADOS — LOCAIS CANDIDATOS PARA HUB
# ═══════════════════════════════════════════════════════
# (nome, latitude, longitude, custo_fixo_R$k/ano, capacidade_unidades/mês)
CANDIDATES = [
    ('São Paulo',      -23.55, -46.63, 5_000, 12_000),
    ('Rio de Janeiro', -22.91, -43.17, 4_500,  9_000),
    ('Belo Horizonte', -19.92, -43.94, 3_000,  8_000),
    ('Brasília',       -15.77, -47.93, 3_500,  7_000),
    ('Curitiba',       -25.43, -49.27, 2_500,  8_000),
    ('Porto Alegre',   -30.03, -51.23, 2_500,  7_000),
    ('Salvador',       -12.97, -38.50, 2_000,  6_000),
    ('Fortaleza',       -3.72, -38.54, 2_000,  6_000),
    ('Recife',          -8.05, -34.88, 2_000,  6_000),
    ('Manaus',          -3.10, -60.02, 3_000,  5_000),
]

# ═══════════════════════════════════════════════════════
# 2. DADOS — ZONAS DE DEMANDA
# ═══════════════════════════════════════════════════════
# (nome, latitude, longitude, demanda_unidades/mês)
DEMAND_ZONES = [
    ('Grande SP',      -23.55, -46.63, 4_000),
    ('Interior SP',    -22.30, -48.00, 1_500),
    ('Grande RJ',      -22.91, -43.17, 2_500),
    ('MG-BH',          -19.92, -43.94, 1_800),
    ('MG-Triângulo',   -18.92, -48.28,   600),
    ('ES',             -20.32, -40.34,   700),
    ('DF+Entorno',     -15.77, -47.93, 1_000),
    ('GO',             -16.69, -49.25,   800),
    ('MT',             -15.60, -56.10,   500),
    ('MS',             -20.44, -54.65,   500),
    ('PR',             -25.43, -49.27, 1_400),
    ('SC',             -27.60, -48.55,   900),
    ('RS',             -30.03, -51.23, 1_300),
    ('BA',             -12.97, -38.50, 1_200),
    ('PE+AL',           -8.05, -34.88,   900),
    ('CE+RN+PB',        -3.72, -38.54, 1_100),
    ('MA+PI',           -2.53, -44.30,   600),
    ('PA+AP',           -1.46, -48.50,   500),
    ('AM+AC+RO+RR',     -3.10, -60.02,   700),
]

# ═══════════════════════════════════════════════════════
# 3. PARÂMETROS
# ═══════════════════════════════════════════════════════
P_MAX        = 3     # máximo de hubs a abrir
COST_PER_KM  = 0.5  # R$ por unidade por km por mês (custo de transporte)

I = len(CANDIDATES)
J = len(DEMAND_ZONES)

cand_names  = [c[0] for c in CANDIDATES]
dem_names   = [d[0] for d in DEMAND_ZONES]
fixed_cost  = [c[3] for c in CANDIDATES]   # R$ mil/ano
capacity    = [c[4] for c in CANDIDATES]   # unidades/mês
demand      = [d[3] for d in DEMAND_ZONES] # unidades/mês

# ═══════════════════════════════════════════════════════
# 4. MATRIZ DE CUSTO DE TRANSPORTE
# ═══════════════════════════════════════════════════════
def haversine_km(lat1, lon1, lat2, lon2):
    """Distância em km entre dois pontos (lat/lon)."""
    R = 6_371
    dlat = radians(lat2 - lat1)
    dlon = radians(lon2 - lon1)
    a = sin(dlat/2)**2 + cos(radians(lat1)) * cos(radians(lat2)) * sin(dlon/2)**2
    return 2 * R * atan2(sqrt(a), sqrt(1 - a))

# transport_cost[i][j] = custo mensal de servir TODA a demanda j a partir de i
#                      = distância(i,j) × demand[j] × COST_PER_KM
distance_km = [
    [haversine_km(CANDIDATES[i][1], CANDIDATES[i][2],
                  DEMAND_ZONES[j][1],  DEMAND_ZONES[j][2])
     for j in range(J)]
    for i in range(I)
]

transport_cost = [
    [distance_km[i][j] * demand[j] * COST_PER_KM for j in range(J)]
    for i in range(I)
]

# ═══════════════════════════════════════════════════════
# 5. MODELO MILP
# ═══════════════════════════════════════════════════════
prob = pulp.LpProblem("Facility_Location", pulp.LpMinimize)

# y[i] ∈ {0,1}   — 1 se o hub i for aberto
y = [pulp.LpVariable(f"y_{i}", cat='Binary') for i in range(I)]

# x[i][j] ∈ [0,1] — fração da demanda j atendida pelo hub i
x = [[pulp.LpVariable(f"x_{i}_{j}", lowBound=0, upBound=1, cat='Continuous')
      for j in range(J)]
     for i in range(I)]

# Objetivo: custo fixo anualizado + custo de transporte mensal × 12
prob += (
    pulp.lpSum(fixed_cost[i] * y[i] for i in range(I)) +
    pulp.lpSum(transport_cost[i][j] * x[i][j]
               for i in range(I) for j in range(J)) * 12 / 1_000,
    "Custo_Total_Anual_kBRL"
)

# R1 — Toda demanda j deve ser atendida
for j in range(J):
    prob += pulp.lpSum(x[i][j] for i in range(I)) == 1, f"demand_{j}"

# R2 — Capacidade do hub i não pode ser excedida
for i in range(I):
    prob += (
        pulp.lpSum(demand[j] * x[i][j] for j in range(J))
        <= capacity[i] * y[i],
        f"cap_{i}"
    )

# R3 — Máximo P_MAX hubs abertos
prob += pulp.lpSum(y[i] for i in range(I)) <= P_MAX, "max_hubs"

# R4 (implícita via R2) — só pode servir j a partir de i se i estiver aberto
# Se y[i] = 0 → cap[i] * y[i] = 0 → Σ_j demand[j] * x[i][j] ≤ 0 → x[i][j] = 0

# ═══════════════════════════════════════════════════════
# 6. RESOLVER
# ═══════════════════════════════════════════════════════
print("Resolvendo CFLP (máx 60s)...")
solver = pulp.PULP_CBC_CMD(msg=0, timeLimit=60)
prob.solve(solver)

status       = pulp.LpStatus[prob.status]
custo_total  = pulp.value(prob.objective)

# ═══════════════════════════════════════════════════════
# 7. RESULTADOS
# ═══════════════════════════════════════════════════════
hubs_abertos = [i for i in range(I) if round(pulp.value(y[i]) or 0) == 1]

# Atribuição de zonas (zona vai para hub de maior fração)
atribuicao = {}
for j in range(J):
    melhor_i = max(range(I), key=lambda i: pulp.value(x[i][j]) or 0)
    atribuicao[j] = melhor_i

# Demanda e distância média por hub
from collections import defaultdict
hub_zonas   = defaultdict(list)
for j, i in atribuicao.items():
    hub_zonas[i].append(j)

# Custo fixo e variável separados
custo_fixo_total = sum(fixed_cost[i] for i in hubs_abertos)
custo_transp_total = sum(
    transport_cost[i][j] * (pulp.value(x[i][j]) or 0)
    for i in range(I) for j in range(J)
) * 12 / 1_000

# ─── Relatório ────────────────────────────────────────────────
print(f"\n{'='*65}")
print(f"  RESULTADO CFLP — LOCALIZAÇÃO DE HUBS")
print(f"{'='*65}")
print(f"  Status                 : {status}")
print(f"  Hubs abertos           : {len(hubs_abertos)} / {P_MAX} máximo")
print(f"  Custo total anual      : R$ {custo_total:>10,.0f} mil")
print(f"    ├─ Custos fixos      : R$ {custo_fixo_total:>10,.0f} mil/ano")
print(f"    └─ Transporte (×12)  : R$ {custo_transp_total:>10,.0f} mil/ano")

print(f"\n  {'Hub':<20} {'Custo Fixo':>12} {'Capacidade':>12} {'Zonas':>6} {'Dem. Coberta':>14}")
print(f"  {'-'*66}")
for i in hubs_abertos:
    zonas_i   = hub_zonas[i]
    dem_coberta = sum(demand[j] for j in zonas_i)
    print(f"  {cand_names[i]:<20} R${fixed_cost[i]:>8,.0f}k  "
          f"{capacity[i]:>10,}  {len(zonas_i):>5}  {dem_coberta:>12,} un/mês")

print(f"\n  Cobertura por hub:")
for i in hubs_abertos:
    print(f"\n  ► {cand_names[i]}")
    for j in hub_zonas[i]:
        frac = pulp.value(x[i][j]) or 0
        dist = distance_km[i][j]
        print(f"      {dem_names[j]:<20} {demand[j]:>5,} un  {dist:>7.0f} km  fração={frac:.2f}")

# Análise contrafactual: e se só 1 hub fosse aberto? (melhor single hub)
print(f"\n  Análise de sensibilidade:")
best_single = min(
    range(I),
    key=lambda i: sum(transport_cost[i][j] for j in range(J)) * 12 / 1_000 + fixed_cost[i]
)
custo_single = (sum(transport_cost[best_single][j] for j in range(J)) * 12 / 1_000
                + fixed_cost[best_single])
print(f"  Custo com 1 hub ({cand_names[best_single]}): R$ {custo_single:,.0f} mil/ano")
print(f"  Custo com {len(hubs_abertos)} hubs (otimizado) : R$ {custo_total:,.0f} mil/ano")
print(f"  Redução ao adicionar hubs   : R$ {custo_single - custo_total:,.0f} mil/ano "
      f"({(custo_single - custo_total)/custo_single*100:.1f}%)")
