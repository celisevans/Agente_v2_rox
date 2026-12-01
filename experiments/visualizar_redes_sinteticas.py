# -*- coding: utf-8 -*-
"""
Visualizador de Redes Sintéticas del Benchmark Piloto
Guarda las topologías generadas y sus rutas mínimas en formato PNG.
"""

import os
import sys
import matplotlib.pyplot as plt
import networkx as nx

# Permitir importar desde src/ y experiments/ sin importar desde dónde se ejecute
BASE_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
sys.path.append(BASE_DIR)

from experiments.benchmark_piloto import generar_red_sintetica
from src.ejercico_rutas_minimas import dijkstra, reconstruir_ruta


def visualizar_y_guardar_red_sintetica(
    num_nodos: int,
    grado_salida: int = 4,
    seed: int = 42,
    carpeta_salida: str = None,
) -> str:
    """Genera una red sintética, calcula su ruta mínima desde R0 al último router y guarda el PNG."""
    if carpeta_salida is None:
        carpeta_salida = os.path.dirname(os.path.abspath(__file__))

    grafo, num_aristas = generar_red_sintetica(
        num_nodos=num_nodos, grado_salida=grado_salida, seed=seed
    )

    origen = "R0"
    destino = f"R{num_nodos - 1}"
    distancias, predecesores = dijkstra(grafo, origen)
    ruta_optima = reconstruir_ruta(predecesores, origen, destino)
    costo_total = round(distancias.get(destino, float("inf")), 2)

    G = nx.DiGraph()
    for u, adyacentes in grafo.items():
        G.add_node(u)
        for v, peso in adyacentes.items():
            G.add_edge(u, v, weight=peso)

    # Ajustar tamaño del lienzo y de los nodos según la escala de la red
    if num_nodos <= 50:
        figsize = (13, 9)
        node_size = 520
        font_size = 7.5
        mostrar_etiquetas_nodos = True
        mostrar_pesos = False
        k_layout = 0.85
    elif num_nodos <= 150:
        figsize = (14, 10)
        node_size = 180
        font_size = 5.5
        mostrar_etiquetas_nodos = False
        mostrar_pesos = False
        k_layout = 0.45
    else:
        figsize = (15, 11)
        node_size = 75
        font_size = 5.0
        mostrar_etiquetas_nodos = False
        mostrar_pesos = False
        k_layout = 0.28

    plt.figure(figsize=figsize, dpi=300)
    pos = nx.spring_layout(G, seed=seed, k=k_layout, iterations=60)

    # Colorear nodos: verde = R0 (origen), dorado = R_final (destino), azul claro = resto
    colores_nodos = []
    for nodo in G.nodes():
        if nodo == origen:
            colores_nodos.append("#2ECC71")
        elif nodo == destino:
            colores_nodos.append("#F1C40F")
        elif ruta_optima and nodo in ruta_optima:
            colores_nodos.append("#58D68D")
        else:
            colores_nodos.append("#AED6F1")

    nx.draw_networkx_nodes(
        G,
        pos,
        node_color=colores_nodos,
        node_size=node_size,
        edgecolors="#2C3E50",
        linewidths=0.8,
    )

    if mostrar_etiquetas_nodos:
        nx.draw_networkx_labels(G, pos, font_size=font_size, font_weight="bold")
    else:
        # En redes grandes, etiquetar solo los nodos que forman parte de la ruta óptima
        etiquetas_clave = {n: n for n in (ruta_optima or [origen, destino])}
        nx.draw_networkx_labels(
            G,
            pos,
            labels=etiquetas_clave,
            font_size=7.5,
            font_weight="bold",
            bbox=dict(boxstyle="round,pad=0.15", fc="white", ec="#27AE60", alpha=0.85),
        )

    # Dibujar topología base con transparencia para apreciar la densidad
    nx.draw_networkx_edges(
        G,
        pos,
        edge_color="#95A5A6",
        alpha=0.25 if num_nodos > 50 else 0.45,
        width=0.7 if num_nodos > 50 else 1.0,
        arrows=True,
        arrowsize=8 if num_nodos > 50 else 12,
        node_size=node_size,
    )

    # Resaltar la ruta mínima encontrada por Dijkstra
    if ruta_optima and len(ruta_optima) > 1:
        aristas_ruta = list(zip(ruta_optima, ruta_optima[1:]))
        nx.draw_networkx_edges(
            G,
            pos,
            edgelist=aristas_ruta,
            edge_color="#E74C3C",
            width=2.6,
            arrows=True,
            arrowsize=16,
            node_size=node_size,
        )

    if mostrar_pesos:
        etiquetas_pesos = {(u, v): f"{d['weight']}" for u, v, d in G.edges(data=True)}
        nx.draw_networkx_edge_labels(G, pos, edge_labels=etiquetas_pesos, font_size=6)

    ruta_texto = " -> ".join(ruta_optima) if ruta_optima else "Sin ruta"
    plt.title(
        f"Red Sintética Benchmark: |V| = {num_nodos} Routers, |E| = {num_aristas} Enlaces (Grado ≈ {grado_salida})\n"
        f"Ruta Óptima Dijkstra ({origen} -> {destino}): Costo = {costo_total} ms ({len(ruta_optima) - 1} saltos)",
        fontsize=11,
        fontweight="bold",
        pad=12,
    )
    plt.axis("off")
    plt.tight_layout()

    nombre_archivo = f"red_sintetica_V{num_nodos}.png"
    ruta_guardado = os.path.join(carpeta_salida, nombre_archivo)
    plt.savefig(ruta_guardado, dpi=300, bbox_inches="tight")
    plt.close()

    print(f"[OK] Gráfica guardada: {ruta_guardado}")
    print(f"     Ruta ({costo_total} ms): {ruta_texto}\n")
    return ruta_guardado


if __name__ == "__main__":
    print("=== GENERANDO VISUALIZACIONES DE REDES SINTÉTICAS (BENCHMARK PILOTO) ===\n")
    # Genera las imágenes para los tamaños del experimento piloto
    tamanos_a_graficar = [50, 150, 300, 600]
    for v in tamanos_a_graficar:
        visualizar_y_guardar_red_sintetica(num_nodos=v, grado_salida=4, seed=42)

    print("Proceso finalizado. Todas las imágenes PNG se guardaron en la carpeta 'experiments/'.")
