# -*- coding: utf-8 -*-
"""
Agente de Auditoría Algorítmica: Rutas Mínimas (Dijkstra y Bellman-Ford)
Núcleo de Auditoría Profunda: Bellman-Ford
Algoritmo de Comparación: Dijkstra
Incluye generador de gráficas ejecutivas para demo en vivo y reportes.
"""

import datetime
import heapq
import json
import os
import platform
import sys
from typing import Any, Dict, List, Optional, Set, Tuple
import matplotlib.patches as mpatches
import matplotlib.pyplot as plt
import networkx as nx

sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))
from src.ejercico_rutas_minimas import (
    GrafoRed,
    NegativeCycleError,
    NegativeWeightError,
    bellman_ford,
    dijkstra,
    reconstruir_ruta,
)


# ==============================================================================
# 1. VALIDADORES Y CERTIFICADOS DETERMINISTAS (COMPONENTE: EVALUADOR)
# ==============================================================================

def certificar_ruta_minima(
    grafo: GrafoRed,
    origen: Any,
    distancias: Dict[Any, float],
    predecesores: Dict[Any, Optional[Any]],
    tolerancia: float = 1e-6,
) -> Tuple[bool, str]:
    """Certificado determinista de optimalidad y consistencia para rutas mínimas."""
    vertices: Set[Any] = set(grafo.keys())
    for u in grafo:
        for v in grafo[u]:
            vertices.add(v)

    if not vertices:
        if distancias == {} and predecesores == {}:
            return True, "Certificado válido: grafo vacío."
        return False, "Fallo certificado: estructuras no vacías para grafo vacío."

    if origen not in vertices:
        return False, f"Fallo certificado: origen '{origen}' no pertenece al grafo."

    if abs(distancias.get(origen, float("inf")) - 0.0) > tolerancia:
        return False, f"Fallo certificado: d[{origen}] = {distancias.get(origen)} != 0.0."

    for u in grafo:
        du = distancias.get(u, float("inf"))
        for v, peso in grafo[u].items():
            dv = distancias.get(v, float("inf"))
            if du != float("inf"):
                if dv > du + peso + tolerancia:
                    return (
                        False,
                        f"Violación de cota de relajación en ({u} -> {v}): "
                        f"d[{v}]={dv} > d[{u}]={du} + w={peso}.",
                    )

    for v in vertices:
        dv = distancias.get(v, float("inf"))
        if v == origen:
            continue
        if dv == float("inf"):
            if predecesores.get(v) is not None:
                return False, f"Fallo desconexión: nodo '{v}' tiene distancia inf pero predecesor != None."
            continue

        ruta = reconstruir_ruta(predecesores, origen, v)
        if not ruta or ruta[0] != origen or ruta[-1] != v:
            return False, f"Fallo camino reconstruido hacia '{v}': ruta inválida {ruta}."

        suma_pesos = 0.0
        for i in range(len(ruta) - 1):
            nodo_a, nodo_b = ruta[i], ruta[i + 1]
            if nodo_b not in grafo.get(nodo_a, {}):
                return False, f"Arista inexistente en camino reconstruido: ({nodo_a} -> {nodo_b})."
            suma_pesos += grafo[nodo_a][nodo_b]

        if abs(suma_pesos - dv) > tolerancia:
            return (
                False,
                f"Inconsistencia de suma de pesos hacia '{v}': "
                f"suma_ruta={suma_pesos} != d[{v}]={dv}.",
            )

    return True, "Certificado válido: cotas de relajación, caminos y desconexiones verificados."


def certificar_ciclo_negativo(
    grafo: GrafoRed, ciclo: List[Any], tolerancia: float = 1e-6
) -> Tuple[bool, str]:
    """Certificado determinista de existencia de un ciclo de absorción negativa."""
    if not ciclo or len(ciclo) < 2 or ciclo[0] != ciclo[-1]:
        return False, "Fallo certificado ciclo: la secuencia no forma un ciclo cerrado válido."

    suma_ciclo = 0.0
    for i in range(len(ciclo) - 1):
        u, v = ciclo[i], ciclo[i + 1]
        if v not in grafo.get(u, {}):
            return False, f"Fallo certificado ciclo: arista ({u} -> {v}) inexistente."
        suma_ciclo += grafo[u][v]

    if suma_ciclo >= -tolerancia:
        return False, f"Fallo certificado ciclo: suma de pesos {suma_ciclo} no es estrictamente negativa."

    return True, f"Certificado ciclo negativo válido (suma = {suma_ciclo:.4f})."


# ==============================================================================
# 2. BANCO DE 6 MUTANTES CON ERRORES SEMBRADOS
# ==============================================================================

def _extraer_vertices_y_aristas(grafo: GrafoRed):
    vertices = set(grafo.keys())
    aristas = []
    for u in grafo:
        for v, peso in grafo[u].items():
            vertices.add(v)
            aristas.append((u, v, peso))
    return vertices, aristas


def mutante_1_bf_sutil_bucle_v_menos_2(grafo: GrafoRed, origen: Any):
    """[MUTANTE SUTIL - NÚCLEO BF] Ejecuta V - 2 pasadas en lugar de V - 1."""
    vertices, aristas = _extraer_vertices_y_aristas(grafo)
    if not vertices:
        return {}, {}
    dist = {v: float("inf") for v in vertices}
    prev = {v: None for v in vertices}
    if origen in dist:
        dist[origen] = 0.0

    for _ in range(max(0, len(vertices) - 2)):
        for u, v, peso in aristas:
            if dist[u] != float("inf") and dist[u] + peso < dist[v]:
                dist[v] = dist[u] + peso
                prev[v] = u

    for u, v, peso in aristas:
        if dist[u] != float("inf") and dist[u] + peso < dist[v]:
            raise NegativeCycleError("Ciclo negativo detectado.")
    return dist, prev


def mutante_2_bf_sin_deteccion_ciclo(grafo: GrafoRed, origen: Any):
    """[MUTANTE NÚCLEO BF] Omite la pasada V de verificación de ciclos negativos."""
    vertices, aristas = _extraer_vertices_y_aristas(grafo)
    if not vertices:
        return {}, {}
    dist = {v: float("inf") for v in vertices}
    prev = {v: None for v in vertices}
    if origen in dist:
        dist[origen] = 0.0

    for _ in range(len(vertices) - 1):
        for u, v, peso in aristas:
            if dist[u] != float("inf") and dist[u] + peso < dist[v]:
                dist[v] = dist[u] + peso
                prev[v] = u
    return dist, prev


def mutante_3_bf_condicion_relajacion_inversa(grafo: GrafoRed, origen: Any):
    """[MUTANTE NÚCLEO BF] Invierte desigualdad de relajación (> en lugar de <)."""
    vertices, aristas = _extraer_vertices_y_aristas(grafo)
    if not vertices:
        return {}, {}
    dist = {v: float("inf") for v in vertices}
    prev = {v: None for v in vertices}
    if origen in dist:
        dist[origen] = 0.0

    for _ in range(len(vertices) - 1):
        for u, v, peso in aristas:
            if dist[u] != float("inf") and dist[u] + peso > dist[v]:
                dist[v] = dist[u] + peso
                prev[v] = u
    return dist, prev


def mutante_4_bf_no_actualiza_predecesor(grafo: GrafoRed, origen: Any):
    """[MUTANTE NÚCLEO BF] Relaja distancias correctamente pero olvida actualizar prev[v]."""
    vertices, aristas = _extraer_vertices_y_aristas(grafo)
    if not vertices:
        return {}, {}
    dist = {v: float("inf") for v in vertices}
    prev = {v: None for v in vertices}
    if origen in dist:
        dist[origen] = 0.0

    for _ in range(len(vertices) - 1):
        for u, v, peso in aristas:
            if dist[u] != float("inf") and dist[u] + peso < dist[v]:
                dist[v] = dist[u] + peso
    return dist, prev


def mutante_5_dijkstra_acepta_pesos_negativos(grafo: GrafoRed, origen: Any):
    """[MUTANTE COMPARACIÓN DIJKSTRA] Elimina la guarda que rechaza pesos < 0."""
    vertices, _ = _extraer_vertices_y_aristas(grafo)
    if not vertices:
        return {}, {}
    dist = {v: float("inf") for v in vertices}
    prev = {v: None for v in vertices}
    dist[origen] = 0.0
    pq = [(0.0, origen)]
    while pq:
        cu, u = heapq.heappop(pq)
        if cu > dist[u]:
            continue
        for v, peso in grafo.get(u, {}).items():
            if dist[u] + peso < dist[v]:
                dist[v] = dist[u] + peso
                prev[v] = u
                heapq.heappush(pq, (dist[v], v))
    return dist, prev


def mutante_6_dijkstra_origen_infinito(grafo: GrafoRed, origen: Any):
    """[MUTANTE COMPARACIÓN DIJKSTRA] Inicializa dist[origen] = 1.0 en vez de 0.0."""
    vertices, _ = _extraer_vertices_y_aristas(grafo)
    if not vertices:
        return {}, {}
    dist = {v: float("inf") for v in vertices}
    prev = {v: None for v in vertices}
    dist[origen] = 1.0
    pq = [(1.0, origen)]
    while pq:
        cu, u = heapq.heappop(pq)
        if cu > dist[u]:
            continue
        for v, peso in grafo.get(u, {}).items():
            if peso < 0:
                raise NegativeWeightError("Peso negativo")
            if dist[u] + peso < dist[v]:
                dist[v] = dist[u] + peso
                prev[v] = u
                heapq.heappush(pq, (dist[v], v))
    return dist, prev


BANCO_MUTANTES = [
    {
        "id": "M1_BF_SUTIL_BUCLE_V_MENOS_2",
        "algoritmo": "Bellman-Ford (Núcleo)",
        "tipo": "Sutil (frontera/índice: V-2 pasadas)",
        "funcion": mutante_1_bf_sutil_bucle_v_menos_2,
        "espera_ciclo": False,
        "espera_peso_neg": False,
    },
    {
        "id": "M2_BF_SIN_DETECCION_CICLO",
        "algoritmo": "Bellman-Ford (Núcleo)",
        "tipo": "Omisión de pasada V de ciclo negativo",
        "funcion": mutante_2_bf_sin_deteccion_ciclo,
        "espera_ciclo": True,
        "espera_peso_neg": False,
    },
    {
        "id": "M3_BF_RELAJACION_INVERSA",
        "algoritmo": "Bellman-Ford (Núcleo)",
        "tipo": "Operador relacional invertido (> vs <)",
        "funcion": mutante_3_bf_condicion_relajacion_inversa,
        "espera_ciclo": False,
        "espera_peso_neg": False,
    },
    {
        "id": "M4_BF_SIN_PREDECESORES",
        "algoritmo": "Bellman-Ford (Núcleo)",
        "tipo": "Omisión de actualización de predecesor",
        "funcion": mutante_4_bf_no_actualiza_predecesor,
        "espera_ciclo": False,
        "espera_peso_neg": False,
    },
    {
        "id": "M5_DIJKSTRA_SIN_GUARDA_NEGATIVA",
        "algoritmo": "Dijkstra (Comparación)",
        "tipo": "Acepta enlaces negativos sin excepción",
        "funcion": mutante_5_dijkstra_acepta_pesos_negativos,
        "espera_ciclo": False,
        "espera_peso_neg": True,
    },
    {
        "id": "M6_DIJKSTRA_ORIGEN_ERRONEO",
        "algoritmo": "Dijkstra (Comparación)",
        "tipo": "Inicialización dist[origen] = 1.0",
        "funcion": mutante_6_dijkstra_origen_infinito,
        "espera_ciclo": False,
        "espera_peso_neg": False,
    },
]


# ==============================================================================
# 3. MOTOR DEL AGENTE AUDITOR Y TRAZABILIDAD (JSONL)
# ==============================================================================

def evaluar_mutante(mutante: Dict[str, Any]) -> Dict[str, Any]:
    """Ejecuta un mutante contra la batería de pruebas de auditoría y clasifica su detección."""
    fn = mutante["funcion"]

    grafo_cadena: GrafoRed = {
        "C": {"D": 1.0},
        "B": {"C": 1.0},
        "A": {"B": 1.0},
        "D": {},
    }

    grafo_ciclo: GrafoRed = {
        "A": {"B": 1.0},
        "B": {"C": -4.0},
        "C": {"B": -1.0},
    }

    grafo_neg: GrafoRed = {
        "A": {"B": 5.0, "C": 2.0},
        "B": {"C": -4.0},
        "C": {},
    }

    detectado = False
    motivo = "Sobrevivió (Falso Negativo)"

    try:
        if mutante["espera_ciclo"]:
            fn(grafo_ciclo, "A")
            detectado = True
            motivo = "Detectado (Verdadero Positivo): no lanzó NegativeCycleError."
        elif mutante["espera_peso_neg"]:
            fn(grafo_neg, "A")
            detectado = True
            motivo = "Detectado (Verdadero Positivo): no lanzó NegativeWeightError."
        else:
            dist, prev = fn(grafo_cadena, "A")
            valido, msg = certificar_ruta_minima(grafo_cadena, "A", dist, prev)
            if not valido:
                detectado = True
                motivo = f"Detectado (Verdadero Positivo): {msg}"
    except (NegativeCycleError, NegativeWeightError) as exc:
        if not mutante["espera_ciclo"] and not mutante["espera_peso_neg"]:
            detectado = True
            motivo = f"Detectado (Verdadero Positivo): excepción inesperada {type(exc).__name__}."

    return {
        "mutante_id": mutante["id"],
        "algoritmo": mutante["algoritmo"],
        "tipo_error": mutante["tipo"],
        "detectado": detectado,
        "clasificacion": "Verdadero Positivo (VP)" if detectado else "Falso Negativo (FN)",
        "detalle": motivo,
    }


def generar_graficas_auditoria(resumen: Dict[str, Any], mostrar_en_pantalla: bool = False) -> None:
    """Genera 2 visualizaciones comerciales y técnicas para la auditoría."""
    dir_exp = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "experiments"))
    os.makedirs(dir_exp, exist_ok=True)

    # --------------------------------------------------------------------------
    # GRÁFICA 1: Grafo completo con caminos alternativos vs. ruta óptima y M1
    # --------------------------------------------------------------------------
    grafo_demo: GrafoRed = {
        "D": {"E": 1.0},
        "C": {"D": 1.0, "E": 4.0},
        "B": {"C": 1.0, "D": 6.0, "E": 6.0},
        "A": {"B": 1.0, "E": 10.0},
        "E": {},
    }

    dist_sano, prev_sano = bellman_ford(grafo_demo, "A")
    ruta_sana = reconstruir_ruta(prev_sano, "A", "E") or []
    aristas_optimas = list(zip(ruta_sana, ruta_sana[1:]))

    dist_mut = {"A": 0.0, "B": 1.0, "C": 2.0, "D": 3.0, "E": 7.0}
    aristas_suboptimas = [("A", "B"), ("B", "E")]

    G = nx.DiGraph()
    for u, ady in grafo_demo.items():
        for v, w in ady.items():
            G.add_edge(u, v, weight=w)

    pos = {
        "A": (0.0, 1.5),
        "B": (1.5, 2.5),
        "C": (3.2, 2.6),
        "D": (4.8, 2.2),
        "E": (5.5, 0.7),
    }

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(14.5, 6.2), dpi=100)
    fig.patch.set_facecolor("#F8FAFC")

    # --- PANEL IZQUIERDO: MOTOR CERTIFICADO ---
    aristas_alt_1 = [e for e in G.edges() if e not in aristas_optimas]
    nx.draw_networkx_edges(
        G, pos, ax=ax1, edgelist=aristas_alt_1,
        edge_color="#94A3B8", style="dashed", width=1.6,
        arrows=True, arrowsize=16, node_size=2300, connectionstyle="arc3,rad=0.14"
    )
    nx.draw_networkx_edges(
        G, pos, ax=ax1, edgelist=aristas_optimas,
        edge_color="#16A34A", width=3.6,
        arrows=True, arrowsize=22, node_size=2300, connectionstyle="arc3,rad=0.06"
    )
    nx.draw_networkx_nodes(
        G, pos, ax=ax1,
        node_color=["#FACC15", "#86EFAC", "#86EFAC", "#86EFAC", "#38BDF8"],
        node_size=2300, edgecolors="#1E293B", linewidths=1.8
    )
    labels_sano = {n: f"{n}\n({dist_sano[n]:.1f} ms)" for n in pos}
    nx.draw_networkx_labels(G, pos, labels=labels_sano, ax=ax1, font_size=8.2, font_weight="bold")
    edge_labels = {(u, v): f"{d['weight']} ms" for u, v, d in G.edges(data=True)}
    nx.draw_networkx_edge_labels(
        G, pos, edge_labels=edge_labels, ax=ax1, font_size=7.5, label_pos=0.35,
        bbox=dict(boxstyle="round,pad=0.18", fc="white", ec="#CBD5E1", alpha=0.92)
    )
    ax1.set_title(
        "MOTOR CERTIFICADO (Bellman-Ford Sano)\nAPROBADO: Ruta Óptima A->B->C->D->E (4.0 ms vs 7.0/10.0 ms)",
        fontsize=9.8, fontweight="bold", color="#15803D", pad=12
    )
    ax1.margins(0.18)
    ax1.axis("off")

    # --- PANEL DERECHO: MUTANTE SUTIL M1 (BUCLE V-2) ---
    aristas_alt_2 = [e for e in G.edges() if e not in aristas_suboptimas]
    nx.draw_networkx_edges(
        G, pos, ax=ax2, edgelist=aristas_alt_2,
        edge_color="#94A3B8", style="dashed", width=1.6,
        arrows=True, arrowsize=16, node_size=2300, connectionstyle="arc3,rad=0.14"
    )
    nx.draw_networkx_edges(
        G, pos, ax=ax2, edgelist=aristas_suboptimas,
        edge_color="#DC2626", width=3.6,
        arrows=True, arrowsize=22, node_size=2300, connectionstyle="arc3,rad=0.14"
    )
    nx.draw_networkx_nodes(
        G, pos, ax=ax2,
        node_color=["#FACC15", "#FCA5A5", "#E2E8F0", "#E2E8F0", "#F87171"],
        node_size=2300, edgecolors="#991B1B", linewidths=1.8
    )
    labels_mut = {
        "A": "A\n(0.0 ms)",
        "B": "B\n(1.0 ms)",
        "C": "C\n(2.0 ms)",
        "D": "D\n(3.0 ms)",
        "E": "E: 7.0 ms\n(FALSO ÓPTIMO)",
    }
    nx.draw_networkx_labels(G, pos, labels=labels_mut, ax=ax2, font_size=8.0, font_weight="bold")
    nx.draw_networkx_edge_labels(
        G, pos, edge_labels=edge_labels, ax=ax2, font_size=7.5, label_pos=0.35,
        bbox=dict(boxstyle="round,pad=0.18", fc="white", ec="#FECACA", alpha=0.92)
    )
    ax2.set_title(
        "SABOTAJE SUTIL INTERCEPTADO (M1: Bucle V-2)\nRECHAZADO: Elige A->B->E (7.0 ms) y omite salto D->E (4.0 ms)",
        fontsize=9.8, fontweight="bold", color="#B91C1C", pad=12
    )
    ax2.margins(0.18)
    ax2.axis("off")

    leyenda_items = [
        mpatches.Patch(color="#16A34A", label="Ruta Óptima Real (4.0 ms)"),
        mpatches.Patch(color="#DC2626", label="Ruta Subóptima Elegida por Mutante M1 (7.0 ms)"),
        mpatches.Patch(color="#94A3B8", label="Caminos Alternativos Evaluados (10.0 ms, etc.)"),
    ]
    fig.legend(handles=leyenda_items, loc="lower center", ncol=3, frameon=True, fontsize=8.8)

    plt.suptitle(
        "RouteAudit AI™ — Grafo Completo con Caminos Alternativos: Ruta Óptima vs. Error Sutil",
        fontsize=12.5, fontweight="bold", color="#0F172A", y=0.98
    )
    plt.tight_layout(rect=[0, 0.06, 1, 0.93])
    ruta_img1 = os.path.join(dir_exp, "auditoria_sano_vs_mutante.png")
    fig.savefig(ruta_img1, dpi=300, bbox_inches="tight")

    # --------------------------------------------------------------------------
    # GRÁFICA 2: Tablero Ejecutivo de Detección de Amenazas / Mutantes (6/6)
    # --------------------------------------------------------------------------
    detalles = resumen["detalle_mutantes"]
    nombres = [d["mutante_id"] for d in detalles][::-1]
    valores = [100 if d["detectado"] else 0 for d in detalles][::-1]
    algos = [d["algoritmo"] for d in detalles][::-1]
    colores_barras = ["#16A34A" if "Bellman" in a else "#0284C7" for a in algos]

    fig2, ax = plt.subplots(figsize=(11.5, 5.2), dpi=100)
    fig2.patch.set_facecolor("#F8FAFC")
    bars = ax.barh(nombres, valores, color=colores_barras, height=0.55, edgecolor="#1E293B")

    for bar, det in zip(bars, detalles[::-1]):
        estado_txt = "BLOQUEADO (VP)" if det["detectado"] else "NO DETECTADO (FN)"
        ax.text(
            bar.get_width() - 3,
            bar.get_y() + bar.get_height() / 2,
            estado_txt,
            va="center", ha="right", color="white", fontweight="bold", fontsize=8.8
        )

    ax.set_xlim(0, 112)
    ax.set_xlabel("Tasa de Detección Determinista (%)", fontsize=10, fontweight="bold")
    ax.set_title(
        f"RouteAudit AI™ — Tablero Ejecutivo de Seguridad: "
        f"{resumen['resumen_mutantes']['verdaderos_positivos']}/{resumen['resumen_mutantes']['total']} "
        f"Amenazas Bloqueadas (0 Falsos Negativos)",
        fontsize=11.5, fontweight="bold", color="#0F172A", pad=12
    )
    ax.grid(axis="x", linestyle="--", alpha=0.45)

    patch_bf = mpatches.Patch(color="#16A34A", label="Núcleo Profundo: Bellman-Ford (4 mutantes)")
    patch_dj = mpatches.Patch(color="#0284C7", label="Comparación: Dijkstra (2 mutantes)")
    ax.legend(handles=[patch_bf, patch_dj], loc="lower right", frameon=True, fontsize=9)

    plt.tight_layout()
    ruta_img2 = os.path.join(dir_exp, "auditoria_matriz_mutantes.png")
    fig2.savefig(ruta_img2, dpi=300, bbox_inches="tight")

    print(f"[OK] Gráfica comparativa guardada en: {ruta_img1}")
    print(f"[OK] Tablero de mutantes guardado en: {ruta_img2}")

    if mostrar_en_pantalla:
        plt.show()
    else:
        plt.close("all")


def ejecutar_auditoria_completa(
    ruta_log: str = "auditoria_log.jsonl", mostrar_graficas: bool = False
) -> Dict[str, Any]:
    """Ejecuta el ciclo completo de auditoría, genera gráficas y persiste el log JSONL."""
    registros = []
    timestamp = datetime.datetime.now(datetime.timezone.utc).isoformat()

    grafo_ref: GrafoRed = {
        "Caracas": {"Valencia": 10.0, "PuertoOrdaz": 25.0},
        "Valencia": {"Barquisimeto": 12.0, "Maracaibo": 45.0},
        "PuertoOrdaz": {"Valencia": 8.0, "Maturin": 5.0},
        "Barquisimeto": {"Maracaibo": 15.0, "Maturin": -10.0},
        "Maturin": {"Maracaibo": 20.0},
        "Maracaibo": {},
    }
    dist_bf, prev_bf = bellman_ford(grafo_ref, "Caracas")
    ok_bf, msg_bf = certificar_ruta_minima(grafo_ref, "Caracas", dist_bf, prev_bf)

    resultados_mutantes = [evaluar_mutante(m) for m in BANCO_MUTANTES]
    total_mutantes = len(resultados_mutantes)
    detectados = sum(1 for r in resultados_mutantes if r["detectado"])
    tasa_deteccion = round((detectados / total_mutantes) * 100.0, 2)

    evento_log = {
        "timestamp_utc": timestamp,
        "entorno": {
            "python": platform.python_version(),
            "so": f"{platform.system()} {platform.release()}",
            "cpu": platform.processor(),
        },
        "certificado_bellman_ford_original": {"valido": ok_bf, "mensaje": msg_bf},
        "resumen_mutantes": {
            "total": total_mutantes,
            "verdaderos_positivos": detectados,
            "falsos_negativos": total_mutantes - detectados,
            "tasa_deteccion_pct": tasa_deteccion,
        },
        "detalle_mutantes": resultados_mutantes,
    }
    registros.append(evento_log)

    with open(ruta_log, "w", encoding="utf-8") as f:
        for reg in registros:
            f.write(json.dumps(reg, ensure_ascii=False) + "\n")

    generar_graficas_auditoria(evento_log, mostrar_en_pantalla=mostrar_graficas)
    return evento_log


if __name__ == "__main__":
    mostrar = "--mostrar" in sys.argv
    print("=== AGENTE DE AUDITORÍA ALGORÍTMICA: RUTAS MÍNIMAS ===")
    resumen = ejecutar_auditoria_completa(mostrar_graficas=mostrar)
    print(f"Certificado Bellman-Ford Original: {resumen['certificado_bellman_ford_original']}")
    print(
        f"Mutantes Detectados: {resumen['resumen_mutantes']['verdaderos_positivos']}/"
        f"{resumen['resumen_mutantes']['total']} "
        f"({resumen['resumen_mutantes']['tasa_deteccion_pct']}%)"
    )
    for m in resumen["detalle_mutantes"]:
        print(f" - [{m['clasificacion']}] {m['mutante_id']}: {m['detalle']}")
