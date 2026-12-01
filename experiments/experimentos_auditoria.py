# -*- coding: utf-8 -*-
"""
Experimento Reproducible Multi-Familia para Auditoría Algorítmica
Evalúa Dijkstra y Bellman-Ford en 3 familias de grafos:
1. Aleatoria (Erdős-Rényi dispersa, |E| ≈ 4|V|)
2. Estructurada (Malla / Grid 2D dirigido)
3. Adversa (Peor caso de cascada inversa para Bellman-Ford)

Reporta mediana y dispersión (IQR: rango intercuartílico Q3 - Q1) sobre 15 repeticiones.
"""

import csv
import os
import random
import statistics
import sys
import time
from typing import Dict, List, Tuple
import matplotlib.pyplot as plt

sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))
from src.ejercico_rutas_minimas import GrafoRed, bellman_ford, dijkstra


def generar_familia_aleatoria(num_nodos: int, seed: int = 42) -> Tuple[GrafoRed, int]:
    """Familia 1: Grafo disperso aleatorio con densidad |E| ≈ 4|V|."""
    rng = random.Random(seed)
    nodos = [f"R{i}" for i in range(num_nodos)]
    grafo: GrafoRed = {n: {} for n in nodos}
    for i, u in enumerate(nodos):
        if i + 1 < num_nodos:
            grafo[u][nodos[i + 1]] = round(rng.uniform(1.0, 20.0), 2)
        while len(grafo[u]) < min(4, num_nodos - 1):
            v = rng.choice(nodos)
            if v != u and v not in grafo[u]:
                grafo[u][v] = round(rng.uniform(1.0, 50.0), 2)
    aristas = sum(len(adj) for adj in grafo.values())
    return grafo, aristas


def generar_familia_estructurada_malla(num_nodos: int, seed: int = 42) -> Tuple[GrafoRed, int]:
    """Familia 2: Topología estructurada en malla 2D (filas x columnas)."""
    rng = random.Random(seed)
    cols = max(2, int(num_nodos ** 0.5))
    filas = max(2, num_nodos // cols)
    total = filas * cols
    grafo: GrafoRed = {f"R{i}": {} for i in range(total)}

    for r in range(filas):
        for c in range(cols):
            idx = r * cols + c
            u = f"R{idx}"
            if c + 1 < cols:
                v_der = f"R{r * cols + (c + 1)}"
                grafo[u][v_der] = round(rng.uniform(2.0, 15.0), 2)
            if r + 1 < filas:
                v_abajo = f"R{(r + 1) * cols + c}"
                grafo[u][v_abajo] = round(rng.uniform(2.0, 15.0), 2)

    aristas = sum(len(adj) for adj in grafo.values())
    return grafo, aristas


def generar_familia_adversa(num_nodos: int) -> Tuple[GrafoRed, int]:
    """Familia 3 (Adversa): Cadena lineal con aristas insertadas en orden inverso
    (R_{V-2}->R_{V-1}, ..., R0->R1) más atajos subóptimos.
    Fuerza a Bellman-Ford a ejecutar las V - 1 pasadas completas sin parada temprana.
    """
    nodos = [f"R{i}" for i in range(num_nodos)]
    grafo: GrafoRed = {n: {} for n in nodos}

    # Inserción en orden inverso para maximizar pasadas de relajación
    for i in range(num_nodos - 2, -1, -1):
        grafo[nodos[i]][nodos[i + 1]] = 1.0

    # Aristas directas desde R0 con peso alto que se relajan en cada iteración
    for i in range(2, num_nodos):
        grafo["R0"][nodos[i]] = float(num_nodos * 2)

    aristas = sum(len(adj) for adj in grafo.values())
    return grafo, aristas


def medir_estadisticas(func, grafo: GrafoRed, origen: str, repeticiones: int = 15) -> Tuple[float, float]:
    """Retorna (mediana_ms, iqr_ms) tras calentamiento."""
    func(grafo, origen)  # Warm-up
    muestras = []
    for _ in range(repeticiones):
        t0 = time.perf_counter()
        func(grafo, origen)
        t1 = time.perf_counter()
        muestras.append((t1 - t0) * 1000.0)

    mediana = statistics.median(muestras)
    cuartiles = statistics.quantiles(muestras, n=4)
    iqr = cuartiles[2] - cuartiles[0]
    return round(mediana, 4), round(iqr, 4)


def ejecutar_experimentos_auditoria():
    tamanos = [50, 150, 300, 600]
    familias = ["Aleatoria", "Estructurada (Malla)", "Adversa (Cascada)"]
    filas_csv: List[Dict[str, object]] = []

    print("=== EXPERIMENTO REPRODUCIBLE DE AUDITORÍA (15 REPETICIONES POR PUNTO) ===")
    print(f"{'Familia':<22} | {'|V|':>5} | {'|E|':>5} | {'Dijk Med(ms)':>12} | {'Dijk IQR':>9} | {'BF Med(ms)':>11} | {'BF IQR':>9} | {'Ratio':>6}")
    print("-" * 98)

    resultados_grafica = {fam: {"v": [], "dijk": [], "bf": []} for fam in familias}

    for fam in familias:
        for v in tamanos:
            if fam == "Aleatoria":
                grafo, e = generar_familia_aleatoria(v, seed=42)
            elif fam == "Estructurada (Malla)":
                grafo, e = generar_familia_estructurada_malla(v, seed=42)
            else:
                grafo, e = generar_familia_adversa(v)

            v_real = len(grafo)
            med_d, iqr_d = medir_estadisticas(dijkstra, grafo, "R0", repeticiones=15)
            med_bf, iqr_bf = medir_estadisticas(bellman_ford, grafo, "R0", repeticiones=15)
            ratio = round(med_bf / med_d, 2) if med_d > 0 else 0.0

            print(
                f"{fam:<22} | {v_real:>5} | {e:>5} | {med_d:>12.4f} | {iqr_d:>9.4f} | "
                f"{med_bf:>11.4f} | {iqr_bf:>9.4f} | {ratio:>5.2f}x"
            )

            resultados_grafica[fam]["v"].append(v_real)
            resultados_grafica[fam]["dijk"].append(med_d)
            resultados_grafica[fam]["bf"].append(med_bf)

            filas_csv.append({
                "familia": fam,
                "vertices": v_real,
                "aristas": e,
                "dijkstra_mediana_ms": med_d,
                "dijkstra_iqr_ms": iqr_d,
                "bellman_ford_mediana_ms": med_bf,
                "bellman_ford_iqr_ms": iqr_bf,
                "ratio_bf_sobre_dijkstra": ratio,
            })

    dir_exp = os.path.dirname(os.path.abspath(__file__))
    ruta_csv = os.path.join(dir_exp, "resultados_auditoria.csv")
    with open(ruta_csv, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=list(filas_csv[0].keys()))
        writer.writeheader()
        writer.writerows(filas_csv)

    # Generar panel de 3 subgráficas por familia topológica
    fig, axes = plt.subplots(1, 3, figsize=(15, 4.8), dpi=300)
    for idx, fam in enumerate(familias):
        ax = axes[idx]
        datos = resultados_grafica[fam]
        ax.plot(datos["v"], datos["dijk"], marker="o", linewidth=2, label="Dijkstra")
        ax.plot(datos["v"], datos["bf"], marker="s", linewidth=2, label="Bellman-Ford")
        ax.set_title(f"Familia: {fam}", fontsize=10, fontweight="bold")
        ax.set_xlabel("Vértices (|V|)")
        if idx == 0:
            ax.set_ylabel("Tiempo Mediano (ms)")
        ax.grid(True, linestyle="--", alpha=0.5)
        ax.legend()

    plt.suptitle(
        "Auditoría Experimental Multi-Familia: Mediana de Tiempo de Ejecución (15 Repeticiones)",
        fontsize=12,
        fontweight="bold",
    )
    plt.tight_layout()
    ruta_png = os.path.join(dir_exp, "grafica_auditoria_familias.png")
    plt.savefig(ruta_png, dpi=300, bbox_inches="tight")
    plt.close()

    print(f"\n[OK] Datos crudos guardados en: {ruta_csv}")
    print(f"[OK] Gráfica comparativa guardada en: {ruta_png}")


if __name__ == "__main__":
    ejecutar_experimentos_auditoria()
