"""
=============================================================
MAIN ANALYSIS — ORQUESTADOR PRINCIPAL
Proyecto  : Analista de Datos – Mercadeo Parques
Metodología: CRISP-DM (6 fases)

ESTRUCTURA DE SCRIPTS:
  01_carga_y_eda_5_1.py        → Fases 1-2: Carga, limpieza, EDA
  02_segmentacion_5.py       → Fases 3-4: RFM + K-Means
  03_smart_pricing_5.py      → Fase  4:   Modelo Smart Pricing
  04_estrategia_kpis_5.py    → Fases 5-6: Estrategia + KPIs
  05_streamlit_app_5_1.py      → Despliegue: Tablero interactivo

CÓMO EJECUTAR:
  python main_analysis.py              # corre scripts 01-04
  streamlit run 05_streamlit_app.py    # lanza el tablero
=============================================================
"""
import sys, io, subprocess, time, os
from pathlib import Path

# Fix encoding para terminales Windows (cp1252)
if sys.stdout.encoding and sys.stdout.encoding.lower() != 'utf-8':
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8', errors='replace')

# ── Directorio raíz del proyecto = donde vive este script ───────────────────
SCRIPT_DIR = Path(__file__).resolve().parent

SCRIPTS = [
    ("01_carga_y_eda_5_1.py",     "Carga, Limpieza y EDA",         "Fases 1-2"),
    ("02_segmentacion_5.py",    "Segmentación RFM + K-Means",     "Fases 3-4"),
    ("03_smart_pricing_5.py",   "Modelo Smart Pricing",           "Fase 4"),
    ("04_estrategia_kpis_5.py", "Estrategia de Mercadeo y KPIs",  "Fases 5-6"),
]

OUTPUTS_ESPERADOS = [
    "outputs/data_clean.parquet",
    "outputs/eda_summary.csv",
    "outputs/01_eda.png",
    "outputs/rfm.parquet",
    "outputs/02_segmentacion.png",
    "outputs/rfm_con_precio.parquet",
    "outputs/pricing_tabla.csv",
    "outputs/03_smart_pricing.png",
    "outputs/estrategia_segmentos.csv",
    "outputs/kpi_framework.csv",
    "outputs/04_estrategia_kpis.png",
]


def banner():
    print("\n" + "═" * 65)
    print("  ANÁLISIS MERCADEO — SMART PRICING PARQUES")
    print("  Metodología: CRISP-DM | Python Pipeline")
    print("═" * 65)
    print(f"\n  Directorio del proyecto: {SCRIPT_DIR}")


def ejecutar_script(script, descripcion, fase):
    script_path = SCRIPT_DIR / script
    print(f"\n  ┌─ {fase}: {descripcion}")
    print(f"  │  Script: {script_path}")
    t0 = time.time()
    # Capturar bytes (NO text=True) para evitar UnicodeDecodeError en Windows cp1252
    # El pipe de subprocess hereda el encoding del sistema aunque PYTHONIOENCODING esté seteado
    env_utf8 = {**os.environ, "PYTHONIOENCODING": "utf-8", "PYTHONUTF8": "1"}
    resultado = subprocess.run(
        [sys.executable, "-u", str(script_path)],
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        env=env_utf8,
        cwd=str(SCRIPT_DIR),
    )
    elapsed = time.time() - t0

    # Decodificar manualmente en UTF-8 con reemplazo seguro
    stdout_txt = resultado.stdout.decode("utf-8", errors="replace") if resultado.stdout else ""
    stderr_txt = resultado.stderr.decode("utf-8", errors="replace") if resultado.stderr else ""

    if resultado.returncode == 0:
        for line in stdout_txt.strip().split("\n"):
            if line.strip():
                print(f"  │  {line}")
        print(f"  └─ OK Completado en {elapsed:.1f}s")
        return True
    else:
        print(f"  └─ ERROR en {script}")
        print("     Detalle:")
        for line in stderr_txt.strip().split("\n")[-20:]:
            print(f"       {line}")
        return False


def verificar_outputs():
    print("\n  Verificando outputs generados:")
    todos_ok = True
    for path in OUTPUTS_ESPERADOS:
        full_path = SCRIPT_DIR / path
        existe = full_path.exists()
        icono  = "✅" if existe else "❌"
        tam    = f"({full_path.stat().st_size / 1024:.0f} KB)" if existe else "(no encontrado)"
        print(f"    {icono} {path} {tam}")
        if not existe:
            todos_ok = False
    return todos_ok


def resumen_final():
    print("\n" + "═" * 65)
    print("  RESUMEN DEL ANÁLISIS — HALLAZGOS CLAVE")
    print("═" * 65)

    findings = [
        ("Retención 2024→2025",    "9.1%  (90.9% de abandono anual)"),
        ("Usuarios únicos totales", "189,384  (304,799 visitas registradas)"),
        ("% con 1 sola visita",     "51.9%  → barrera de recurrencia crítica"),
        ("% con ≥3 visitas",        "7.1%   → meta: llevar al 15%"),
        ("Segmento puente (2v)",    "56,899 usuarios a 1 visita del umbral"),
        ("INSIGHT 1 — Jóvenes",     "19-25: mayor valor ($7,363) + menor retención (5.6%)"),
        ("INSIGHT 2 — Elasticidad", "r = –0.89: precio cae $243 por cada visita adicional"),
        ("Descuento máximo",        "30%  (tope del modelo smart pricing)"),
        ("Impacto moderado (20%)",  "~$65.5M COP en 6 meses — escenario conservador"),
    ]
    for label, valor in findings:
        print(f"  • {label:<30}: {valor}")

    print("\n  SEGMENTOS PRIORITARIOS PARA ACCIÓN:")
    segmentos = [
        ("P1", "Potencial Recurrente", "11,476", "Campaña 3ª visita –15%"),
        ("P2", "En Riesgo",            "32,073", "Reactivación –20%"),
        ("P3", "Joven 19-25",          " 6,785", "Plan Joven Activo"),
        ("P4", "Nuevo Prometedor",      " 3,026", "Onboarding digital"),
    ]
    for p, seg, n, accion in segmentos:
        print(f"  [{p}] {seg:<25} ({n} usuarios)  →  {accion}")

    print("\n  PARA LANZAR EL TABLERO INTERACTIVO:")
    print(f"    streamlit run \"{SCRIPT_DIR / '05_streamlit_app.py'}\"")
    print("═" * 65 + "\n")


def main():
    banner()
    t_total = time.time()
    errores = []

    print("\n  Iniciando pipeline CRISP-DM...")

    for script, descripcion, fase in SCRIPTS:
        ok = ejecutar_script(script, descripcion, fase)
        if not ok:
            errores.append(script)

    print("\n" + "─" * 65)
    ok_outputs = verificar_outputs()

    if errores:
        print(f"\n  ⚠️  Scripts con errores: {', '.join(errores)}")
    else:
        print(f"\n  ✅ Pipeline completado sin errores.")

    print(f"  ⏱️  Tiempo total: {time.time() - t_total:.1f}s")

    if ok_outputs and not errores:
        resumen_final()
    else:
        print("\n  Revisa los errores antes de lanzar el tablero.\n")


if __name__ == "__main__":
    main()