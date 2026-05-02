# Facility Location — Mixed Integer Programming

A **Mixed Integer Linear Programming (MILP)** model for strategic hub placement, minimizing the sum of fixed opening costs and recurring transportation costs across a regional distribution network.

## Problem Statement

Given:
- A set of **candidate hub locations**, each with a fixed annual opening cost and monthly capacity
- A set of **demand zones**, each with a monthly demand volume and geographic coordinates
- A budget of **at most P hubs** to open

**Goal:** Choose which hubs to open and how to assign demand zones to hubs to minimize total annual cost (fixed + transport), subject to capacity constraints.

## Mathematical Model

**Variables:**

$$y_i \in \{0,1\} \quad \text{1 if hub } i \text{ is opened}$$

$$x_{ij} \in [0,1] \quad \text{fraction of demand zone } j \text{ served by hub } i$$

**Objective (minimize total annual cost):**

$$\min \sum_{i} f_i \cdot y_i + 12 \sum_{i}\sum_{j} c_{ij} \cdot x_{ij}$$

where $c_{ij} = \text{dist}(i,j) \times d_j \times \alpha$ (monthly transport cost to fully serve zone $j$ from $i$)

**Constraints:**

| # | Formula | Meaning |
|---|---|---|
| R1 | $\sum_i x_{ij} = 1 \;\forall j$ | All demand must be served |
| R2 | $\sum_j d_j \cdot x_{ij} \leq \text{CAP}_i \cdot y_i \;\forall i$ | Capacity + hub must be open |
| R3 | $\sum_i y_i \leq P$ | Budget: max P hubs |
| R4 | $x_{ij} \in [0,1],\; y_i \in \{0,1\}$ | Variable domains |

> R2 is the key "linking constraint" — it simultaneously enforces capacity and ensures zones can only be assigned to open hubs.

## Why MILP (not pure BIP)?

Unlike Cases 1 and 2, here `x_ij` is **continuous** (a fraction). A zone's demand can be split across multiple hubs when capacity forces it. This makes it a true Mixed Integer Program: binary `y` + continuous `x`.

## Default Instance

| Parameter | Value |
|---|---|
| Candidate hubs | 10 Brazilian cities |
| Demand zones | 19 regional zones |
| Max hubs to open | 3 |
| Transport cost | R$0.50 / unit / km / month |
| Distance metric | Haversine (real-world great-circle) |

## Sample Output

```
==================================================================
  RESULTADO CFLP — LOCALIZAÇÃO DE HUBS
==================================================================
  Status                 : Optimal
  Hubs abertos           : 3 / 3 máximo
  Custo total anual      : R$    72,115 mil
    ├─ Custos fixos      : R$    10,500 mil/ano
    └─ Transporte (×12)  : R$    61,615 mil/ano

  Hub               Fixed Cost   Capacity   Zones   Demand Covered
  -----------------------------------------------------------------
  São Paulo         R$5,000k      12,000       7       12,300 un/mo
  Brasília          R$3,500k       7,000       7        5,900 un/mo
  Fortaleza         R$2,000k       6,000       5        4,300 un/mo

  Sensitivity: 1-hub baseline (São Paulo only): R$115,292k/yr
  Savings with 3 hubs: R$43,177k/yr (37.5%)
```

## Usage

```bash
pip install -r requirements.txt
python facility_location.py
```

Configure the instance by editing `CANDIDATES`, `DEMAND_ZONES`, and `P_MAX` at the top of `facility_location.py`.

## References

- Daskin, M.S. *Network and Discrete Location*. Wiley, 1995.
- Cornuejols, G. et al. "A comparison of heuristics and relaxations for the capacitated plant location problem." *European Journal of Operational Research*, 1991.
- PuLP / CBC documentation
