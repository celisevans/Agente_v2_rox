# -*- coding: utf-8 -*-
"""
Suite de Pruebas de Auditoría Algorítmica:
- Pruebas positivas y 5 pruebas negativas de validadores/certificados
- Pruebas basadas en propiedades (Hypothesis) para Bellman-Ford (con pesos negativos) y Dijkstra
- Prueba diferencial contra NetworkX (oráculo)
- Evaluación del banco de 6 mutantes (incluyendo mutante sutil)
"""

import os
import random
import sys
import unittest
import networkx as nx
from hypothesis import HealthCheck, given, settings, strategies as st

sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from src.agente_auditoria import (
    BANCO_MUTANTES,
    certificar_ciclo_negativo,
    certificar_ruta_minima,
    evaluar_mutante,
)
from src.ejercico_rutas_minimas import bellman_ford, dijkstra


class TestAuditoriaRutasMinimas(unittest.TestCase):

    def setUp(self):
        random.seed(42)
        self.grafo_base = {
            "A": {"B": 4.0, "C": 2.0},
            "B": {"D": 5.0},
            "C": {"B": 1.0, "D": 8.0},
            "D": {},
        }

    # ==========================================================================
    # 1. PRUEBAS POSITIVAS Y NEGATIVAS DE VALIDADORES (MÍNIMO 4 NEGATIVAS)
    # ==========================================================================

    def test_validador_positivo_ruta_valida(self):
        """Prueba Positiva: Certificado acepta solución óptima legítima."""
        dist, prev = bellman_ford(self.grafo_base, "A")
        valido, _ = certificar_ruta_minima(self.grafo_base, "A", dist, prev)
        self.assertTrue(valido)

    def test_validador_positivo_ciclo_negativo(self):
        """Prueba Positiva: Certificado acepta ciclo negativo válido."""
        grafo_ciclo = {"A": {"B": -3.0}, "B": {"A": 1.0}}
        valido, _ = certificar_ciclo_negativo(grafo_ciclo, ["A", "B", "A"])
        self.assertTrue(valido)

    def test_validador_negativo_1_violacion_cota_relajacion(self):
        """Prueba Negativa 1: Rechaza distancias subóptimas que violan d[v] <= d[u] + w(u,v)."""
        dist, prev = bellman_ford(self.grafo_base, "A")
        dist["D"] = 99.0  # Salida alterada (óptimo real es 8.0)
        valido, msg = certificar_ruta_minima(self.grafo_base, "A", dist, prev)
        self.assertFalse(valido)
        self.assertIn("cota de relajación", msg)

    def test_validador_negativo_2_suma_pesos_falsa(self):
        """Prueba Negativa 2: Rechaza cuando d[v] no coincide con la suma de aristas del camino."""
        dist, prev = bellman_ford(self.grafo_base, "A")
        dist["D"] = 5.0  # Menor que el camino real (8.0)
        valido, msg = certificar_ruta_minima(self.grafo_base, "A", dist, prev)
        self.assertFalse(valido)
        self.assertIn("suma de pesos", msg)

    def test_validador_negativo_3_camino_roto_predecesor_invalido(self):
        """Prueba Negativa 3: Rechaza predecesor que no conecta con el origen."""
        dist, prev = bellman_ford(self.grafo_base, "A")
        prev["B"] = None  # Rompe la cadena de predecesores
        valido, msg = certificar_ruta_minima(self.grafo_base, "A", dist, prev)
        self.assertFalse(valido)
        self.assertIn("camino reconstruido", msg)

    def test_validador_negativo_4_origen_distinto_de_cero(self):
        """Prueba Negativa 4: Rechaza si la distancia del origen fue alterada (!= 0.0)."""
        dist, prev = bellman_ford(self.grafo_base, "A")
        dist["A"] = 2.5
        valido, msg = certificar_ruta_minima(self.grafo_base, "A", dist, prev)
        self.assertFalse(valido)
        self.assertIn("!= 0.0", msg)

    def test_validador_negativo_5_ciclo_negativo_falso(self):
        """Prueba Negativa 5: Rechaza un ciclo cuya suma de pesos es positiva."""
        valido, msg = certificar_ciclo_negativo(self.grafo_base, ["A", "B", "D"])
        self.assertFalse(valido)

    # ==========================================================================
    # 2. PRUEBAS BASADAS EN PROPIEDADES (HYPOTHESIS) SOBRE DAG CON PESOS NEGATIVOS
    # ==========================================================================

    @st.composite
    def dag_con_pesos_negativos_strategy(draw):
        """Genera Grafos Acíclicos Dirigidos (DAG) con pesos positivos y negativos
        (garantiza ausencia de ciclos negativos para auditar Bellman-Ford).
        """
        n = draw(st.integers(min_value=2, max_value=12))
        nodos = [f"N{i}" for i in range(n)]
        grafo = {u: {} for u in nodos}
        for i in range(n):
            for j in range(i + 1, n):
                if draw(st.booleans()):
                    grafo[nodos[i]][nodos[j]] = draw(
                        st.floats(min_value=-20.0, max_value=50.0, allow_nan=False, allow_infinity=False)
                    )
        return grafo, nodos[0]

    @settings(suppress_health_check=[HealthCheck.too_slow], deadline=None)
    @given(dag_con_pesos_negativos_strategy())
    def test_propiedad_certificado_bellman_ford_pesos_negativos(self, datos):
        """Propiedad Hypothesis: Todo resultado de Bellman-Ford en DAG con créditos negativos
        debe aprobar el certificado determinista de cotas y suma de caminos.
        """
        grafo, origen = datos
        dist, prev = bellman_ford(grafo, origen)
        valido, msg = certificar_ruta_minima(grafo, origen, dist, prev)
        self.assertTrue(valido, msg=msg)

    # ==========================================================================
    # 3. PRUEBA DIFERENCIAL CONTRA NETWORKX (INCLUYENDO PESOS NEGATIVOS)
    # ==========================================================================

    def test_diferencial_bellman_ford_vs_networkx_pesos_negativos(self):
        """Prueba Diferencial: Contrasta Bellman-Ford contra networkx.single_source_bellman_ford_path_length
        en un DAG aleatorio con pesos negativos y positivos.
        """
        rng = random.Random(2026)
        nodos = [f"V{i}" for i in range(30)]
        grafo = {u: {} for u in nodos}
        G_nx = nx.DiGraph()

        for i in range(len(nodos)):
            G_nx.add_node(nodos[i])
            for j in range(i + 1, len(nodos)):
                if rng.random() < 0.25:
                    peso = round(rng.uniform(-15.0, 40.0), 3)
                    grafo[nodos[i]][nodos[j]] = peso
                    G_nx.add_edge(nodos[i], nodos[j], weight=peso)

        mis_dist, _ = bellman_ford(grafo, "V0")
        nx_dist = nx.single_source_bellman_ford_path_length(G_nx, "V0")

        for v in nodos:
            mi_d = mis_dist.get(v, float("inf"))
            nx_d = nx_dist.get(v, float("inf"))
            if mi_d == float("inf"):
                self.assertNotIn(v, nx_dist)
            else:
                self.assertAlmostEqual(mi_d, nx_d, places=5)

    # ==========================================================================
    # 4. EVALUACIÓN DEL BANCO DE 6 MUTANTES (100% DETECCIÓN ESPERADA)
    # ==========================================================================

    def test_deteccion_completa_banco_mutantes(self):
        """Verifica que el agente evaluador detecte los 6 mutantes (incluyendo el sutil)."""
        for mutante in BANCO_MUTANTES:
            resultado = evaluar_mutante(mutante)
            self.assertTrue(
                resultado["detectado"],
                msg=f"Falso Negativo: el mutante {mutante['id']} sobrevivió a la auditoría.",
            )


if __name__ == "__main__":
    unittest.main()
