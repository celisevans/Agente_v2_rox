# -*- coding: utf-8 -*-
"""
Script Maestro de Reproducibilidad (Un Solo Comando: python make_all.py)
Ejecuta desde un clon limpio toda la validación formal, el agente de auditoría
algorítmica (banco de mutantes, gráficas visuales y trazabilidad JSONL) y los
experimentos multi-familia.
"""

import os
import subprocess
import sys


def ejecutar_paso(descripcion: str, comando: list) -> None:
    print("\n" + "=" * 75)
    print(f"EJECUTANDO: {descripcion}")
    print(f"COMANDO:    {' '.join(comando)}")
    print("=" * 75)
    resultado = subprocess.run(comando, check=False)
    if resultado.returncode != 0:
        print(f"\n[ERROR] Falló el paso '{descripcion}' con código {resultado.returncode}.")
        sys.exit(resultado.returncode)


def main():
    raiz = os.path.dirname(os.path.abspath(__file__))
    os.chdir(raiz)
    py = sys.executable

    ejecutar_paso(
        "1/3 Suite de Pruebas Unitarias, Propiedades (Hypothesis), Diferenciales y Mutantes",
        [py, "-m", "pytest", "-v"],
    )

    ejecutar_paso(
        "2/3 Agente de Auditoría Algorítmica (Certificados + 6 Mutantes + Gráficas + Log JSONL)",
        [py, os.path.join("src", "agente_auditoria.py")],
    )

    ejecutar_paso(
        "3/3 Experimentos Reproducibles Multi-Familia (Mediana e IQR)",
        [py, os.path.join("experiments", "experimentos_auditoria.py")],
    )

    print("\n" + "=" * 75)
    print("[ÉXITO TOTAL] Todos los artefactos de auditoría y reproducibilidad fueron generados:")
    print(" - auditoria_log.jsonl")
    print(" - experiments/auditoria_sano_vs_mutante.png")
    print(" - experiments/auditoria_matriz_mutantes.png")
    print(" - experiments/resultados_auditoria.csv")
    print(" - experiments/grafica_auditoria_familias.png")
    print("=" * 75)


if __name__ == "__main__":
    main()
