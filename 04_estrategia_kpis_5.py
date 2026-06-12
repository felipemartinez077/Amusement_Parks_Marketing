"""
=============================================================
SCRIPT 04 — ESTRATEGIA DE MERCADO Y KPIs
Proyecto  : Analista de Datos – Mercadeo Parques
Metodología: CRISP-DM | Fases 5 y 6 — Evaluación y Despliegue
Entrada   : outputs/rfm_con_precio.parquet
Salidas   : outputs/04_estrategia_kpis.png
            outputs/estrategia_segmentos.csv
            outputs/kpi_framework.csv
=============================================================
"""
import sys, io
if sys.stdout.encoding and sys.stdout.encoding.lower() != 'utf-8':
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8', errors='replace')


import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
import matplotlib.patches as mpatches
import matplotlib.gridspec as gridspec
import warnings
import os
from pathlib import Path

warnings.filterwarnings("ignore")

SCRIPT_DIR  = Path(__file__).resolve().parent
OUTPUTS_DIR = SCRIPT_DIR / "outputs"
OUTPUTS_DIR.mkdir(exist_ok=True)

# ─────────────────────────────────────────────
# 1. CARGA
# ─────────────────────────────────────────────
print("\n[04] Cargando datos...")
rfm = pd.read_parquet(OUTPUTS_DIR / "rfm_con_precio.parquet")

AZUL   = "#1B4F72"
ROJO   = "#C0392B"
VERDE  = "#1E8449"
NARANJA = "#D68910"
MORADO = "#6C3483"
GRIS   = "#BDC3C7"

# ─────────────────────────────────────────────
# 2. ESTRATEGIA POR SEGMENTO
# ─────────────────────────────────────────────
print("[04] Definiendo estrategia por segmento...")

estrategia = [
    {
        "prioridad": 1,
        "segmento": "Potencial Recurrente",
        "n_usuarios": int((rfm["rfm_label"] == "Potencial Recurrente").sum()),
        "descripcion": "2 visitas, reciente, precio alto → a 1 visita del umbral",
        "accion": "Campaña 'Tu 3ª visita con –15%' vía QR en parque + email",
        "canal": "Email marketing + QR físico en taquilla + Push App",
        "mensaje": "¡Ya casi eres recurrente! Tu próxima entrada te cuesta menos.",
        "ventana": "60 días",
        "kpi_tactico": "Tasa conv. 2→3 visitas en 60 días",
        "meta": "20%",
        "color": ROJO,
    },
    {
        "prioridad": 2,
        "segmento": "En Riesgo",
        "n_usuarios": int((rfm["rfm_label"] == "En Riesgo").sum()),
        "descripcion": "Historial de visitas, pero inactivos > 6 meses",
        "accion": "Campaña reactivación 'Te extrañamos' con descuento –20%",
        "canal": "Email personalizado + Retargeting Meta Ads + WhatsApp",
        "mensaje": "Han pasado meses desde tu última visita. Vuelve con descuento.",
        "ventana": "45 días",
        "kpi_tactico": "Tasa de reactivación en 45 días",
        "meta": "10%",
        "color": MORADO,
    },
    {
        "prioridad": 3,
        "segmento": "Joven (19-25) — Nuevo Captado",
        "n_usuarios": int(rfm[rfm["segmento_edad"] == "Joven (19-25)"].shape[0]),
        "descripcion": "Mayor valor unitario ($7,363 COP) + menor recurrencia (5.6%)",
        "accion": "Plan 'Joven Activo': 3 entradas al precio de 2.5 + acceso nocturno",
        "canal": "Instagram/TikTok Ads + Alianzas universitarias + Influencers",
        "mensaje": "Más diversión, menos costo. Plan especial para jóvenes.",
        "ventana": "Campaña trimestral",
        "kpi_tactico": "CAC jóvenes nuevos + ARPU jóvenes recurrentes",
        "meta": "Recurrencia joven: 10%",
        "color": NARANJA,
    },
    {
        "prioridad": 4,
        "segmento": "Nuevo Prometedor",
        "n_usuarios": int((rfm["rfm_label"] == "Nuevo Prometedor").sum()),
        "descripcion": "Primera visita reciente, sin historial previo",
        "accion": "Onboarding digital: email serie 3 pasos + cupón 2ª visita –10%",
        "canal": "Email automatizado (D+1, D+7, D+14) + WhatsApp Business",
        "mensaje": "Bienvenido. Tu próxima visita ya tiene descuento esperándote.",
        "ventana": "30 días",
        "kpi_tactico": "Tasa de 2ª visita en 30 días",
        "meta": "15%",
        "color": VERDE,
    },
]

est_df = pd.DataFrame(
    [{k: v for k, v in e.items() if k != "color"} for e in estrategia]
)
est_df.to_csv(OUTPUTS_DIR / "estrategia_segmentos.csv", index=False)

print("\n" + "═" * 65)
print("  ESTRATEGIA DE MERCADEO POR SEGMENTO PRIORIZADO")
print("═" * 65)
for e in estrategia:
    print(f"\n  [P{e['prioridad']}] {e['segmento']}  ({e['n_usuarios']:,} usuarios)")
    print(f"    Descripción : {e['descripcion']}")
    print(f"    Acción      : {e['accion']}")
    print(f"    Canal       : {e['canal']}")
    print(f"    Ventana     : {e['ventana']}")
    print(f"    KPI táctico : {e['kpi_tactico']}  → Meta: {e['meta']}")
print("═" * 65)

# ─────────────────────────────────────────────
# 3. FRAMEWORK DE KPIs
# ─────────────────────────────────────────────
print("\n[04] Definiendo framework de KPIs...")

kpis = [
    {"categoria": "Retención",    "kpi": "Tasa de Retención Interanual",     "definicion": "% usuarios activos en año N que regresan en año N+1",                     "baseline": "9.1%",    "meta": "15%",    "frecuencia": "Mensual",      "relevancia": "Indicador central: mide si el negocio retiene base de usuarios."},
    {"categoria": "Retención",    "kpi": "Tasa de Recurrencia (≥3 visitas)", "definicion": "% usuarios con 3 o más visitas en el año en curso",                       "baseline": "7.1%",    "meta": "15%",    "frecuencia": "Mensual",      "relevancia": "Valida la efectividad del smart pricing en alcanzar el umbral clave."},
    {"categoria": "Frecuencia",   "kpi": "Visitas Promedio por Usuario/Año", "definicion": "Total visitas / usuarios únicos activos en el período",                    "baseline": "1.4",     "meta": "2.0",    "frecuencia": "Mensual",      "relevancia": "Mide el progreso hacia la recurrencia como comportamiento habitual."},
    {"categoria": "Frecuencia",   "kpi": "Tasa de Conversión 2→3 Visitas",  "definicion": "% usuarios con exactamente 2 visitas que llegan a la 3ª en 60 días",       "baseline": "N/A",     "meta": "20%",    "frecuencia": "Semanal",      "relevancia": "KPI crítico: es el segmento puente de 56,899 usuarios accionables."},
    {"categoria": "Valor",        "kpi": "ARPU (Ingreso Promedio/Usuario)",  "definicion": "Ingresos totales / usuarios activos únicos en el período",                 "baseline": "$5,342",  "meta": "+10%",   "frecuencia": "Mensual",      "relevancia": "Mide si el smart pricing genera valor neto positivo o erosiona ingresos."},
    {"categoria": "Valor",        "kpi": "LTV proyectado por segmento",      "definicion": "ARPU × frecuencia esperada × horizonte (12 meses)",                        "baseline": "N/A",     "meta": "+20%",   "frecuencia": "Trimestral",   "relevancia": "Permite priorizar inversión de marketing por valor de largo plazo."},
    {"categoria": "Adquisición",  "kpi": "Nuevos Usuarios por Mes",          "definicion": "Usuarios con primera visita en el mes en curso",                           "baseline": "~6,808",  "meta": "+15%",   "frecuencia": "Mensual",      "relevancia": "Controla si las acciones de atracción están generando nuevos flujos."},
    {"categoria": "Adquisición",  "kpi": "CAC por Segmento y Canal",         "definicion": "Inversión en marketing / nuevos usuarios adquiridos por canal",            "baseline": "N/A",     "meta": "<$15K",  "frecuencia": "Por campaña",  "relevancia": "Permite optimizar presupuesto de medios por eficiencia de canal."},
    {"categoria": "Reactivación", "kpi": "Tasa de Reactivación",             "definicion": "% usuarios 'En Riesgo' que regresan tras campaña de reactivación",        "baseline": "N/A",     "meta": "10%",    "frecuencia": "Por campaña",  "relevancia": "Mide el retorno de inversión en la base histórica de usuarios perdidos."},
    {"categoria": "Satisfacción", "kpi": "NPS por Parque",                   "definicion": "Net Promoter Score medido post-visita por sede",                           "baseline": "N/A",     "meta": ">50",    "frecuencia": "Trimestral",   "relevancia": "La satisfacción precede a la recurrencia; un NPS bajo predice churn."},
]

kpi_df = pd.DataFrame(kpis)
kpi_df.to_csv(OUTPUTS_DIR / "kpi_framework.csv", index=False)

print("\n  Framework de KPIs definido:")
for cat, grp in kpi_df.groupby("categoria"):
    print(f"\n  [{cat}]")
    for _, row in grp.iterrows():
        print(f"    • {row['kpi']} | Baseline: {row['baseline']} → Meta: {row['meta']} | {row['frecuencia']}")

# ─────────────────────────────────────────────
# 4. VISUALIZACIONES
# ─────────────────────────────────────────────
print("\n[04] Generando visualizaciones estrategia y KPIs...")

plt.rcParams.update({
    "font.family": "DejaVu Sans",
    "axes.spines.top": False,
    "axes.spines.right": False,
    "axes.titlesize": 11,
    "axes.titleweight": "bold",
})

fig = plt.figure(figsize=(18, 13))
fig.patch.set_facecolor("#F2F3F4")
gs = gridspec.GridSpec(3, 3, figure=fig, hspace=0.55, wspace=0.4)
fig.suptitle("Estrategia de Mercadeo y Framework de KPIs — Smart Pricing Parques",
             fontsize=15, fontweight="bold", color=AZUL, y=1.01)

# ── 4.1 Mapa de segmentos: recencia vs frecuencia
ax = fig.add_subplot(gs[0, :2])
for e in estrategia:
    sub = rfm[rfm["rfm_label"].str.contains(e["segmento"].split("—")[0].strip(), regex=False)]
    if sub.empty and "Joven" in e["segmento"]:
        sub = rfm[rfm["segmento_edad"] == "Joven (19-25)"]
    if sub.empty:
        continue
    ax.scatter(sub["recencia"].mean(), sub["frecuencia"].mean(),
               s=min(e["n_usuarios"] / 10, 3000), color=e["color"], alpha=0.85,
               label=f"P{e['prioridad']}: {e['segmento']}\n({e['n_usuarios']:,} usuarios)",
               zorder=3)
ax.scatter(rfm["recencia"], rfm["frecuencia"], s=2, color=GRIS, alpha=0.06, zorder=1)
ax.axvline(180, color=AZUL, lw=1, ls="--", alpha=0.4)
ax.axhline(3,   color=AZUL, lw=1, ls="--", alpha=0.4)
ax.text(185, 3.3, "Umbral\nrecurrencia", fontsize=7, color=AZUL, alpha=0.7)
ax.text(185, 0.2, "Activos\nrecientes",  fontsize=7, color=AZUL, alpha=0.7)
ax.set_title("Mapa de Segmentos — Recencia vs Frecuencia\n(tamaño del punto = volumen de usuarios)")
ax.set_xlabel("Días desde última visita (menor = más reciente)")
ax.set_ylabel("Visitas del usuario")
ax.set_xlim(0, max(rfm["recencia"].quantile(0.98), 1))
ax.set_ylim(0, 10)
ax.legend(fontsize=8, loc="upper right")

# ── 4.2 Prioridad de segmentos por tamaño
ax = fig.add_subplot(gs[0, 2])
segs  = [e["segmento"].replace("—", "\n") for e in sorted(estrategia, key=lambda x: x["n_usuarios"])]
sizes  = [e["n_usuarios"]                  for e in sorted(estrategia, key=lambda x: x["n_usuarios"])]
colors = [e["color"]                        for e in sorted(estrategia, key=lambda x: x["n_usuarios"])]
bars = ax.barh(segs, sizes, color=colors)
ax.set_title("Volumen de Segmentos\nPrioritarios")
ax.xaxis.set_major_formatter(plt.FuncFormatter(lambda v, _: f"{v:,.0f}"))
ax.bar_label(bars, fmt="{:,.0f}", fontsize=8, padding=3)
ax.tick_params(axis="y", labelsize=7)

# ── 4.3 Tabla estrategia
ax = fig.add_subplot(gs[1, :])
ax.axis("off")
col_labels = ["P", "Segmento", "Nº Usuarios", "Acción Principal", "Canal", "Ventana", "Meta KPI"]
tabla_data = [
    [str(e["prioridad"]),
     e["segmento"],
     f"{e['n_usuarios']:,}",
     e["accion"][:60]  + "…" if len(e["accion"]) > 60  else e["accion"],
     e["canal"][:45]   + "…" if len(e["canal"]) > 45   else e["canal"],
     e["ventana"],
     e["meta"]]
    for e in estrategia
]
tbl = ax.table(cellText=tabla_data, colLabels=col_labels, loc="center", cellLoc="left")
tbl.auto_set_font_size(False)
tbl.set_fontsize(8.5)
tbl.scale(1, 2.1)
for j in range(len(col_labels)):
    tbl[0, j].set_facecolor(AZUL)
    tbl[0, j].set_text_props(color="white", fontweight="bold")
for i, e in enumerate(estrategia, start=1):
    tbl[i, 0].set_facecolor(e["color"])
    tbl[i, 0].set_text_props(color="white", fontweight="bold")
    for j in range(1, len(col_labels)):
        tbl[i, j].set_facecolor("#FDFEFE" if i % 2 == 0 else "#EBF5FB")
ax.set_title("Mapa de Acciones por Segmento Priorizado",
             fontsize=11, fontweight="bold", color=AZUL, pad=8)

# ── 4.4 KPI Tabla
ax2 = fig.add_subplot(gs[2, :])
ax2.axis("off")
kpi_col_labels = ["Categoría", "KPI", "Baseline", "Meta", "Frecuencia", "¿Por qué es relevante?"]
kpi_tabla_data = [
    [row["categoria"], row["kpi"], row["baseline"], row["meta"], row["frecuencia"],
     row["relevancia"][:70] + "…" if len(row["relevancia"]) > 70 else row["relevancia"]]
    for _, row in kpi_df.iterrows()
]
tbl2 = ax2.table(cellText=kpi_tabla_data, colLabels=kpi_col_labels, loc="center", cellLoc="left")
tbl2.auto_set_font_size(False)
tbl2.set_fontsize(7.5)
tbl2.scale(1, 1.65)
CAT_COLS = {
    "Retención":    "#1A5276",
    "Frecuencia":   "#1E8449",
    "Valor":        "#D68910",
    "Adquisición":  "#6C3483",
    "Reactivación": "#C0392B",
    "Satisfacción": "#117A65",
}
for j in range(len(kpi_col_labels)):
    tbl2[0, j].set_facecolor(AZUL)
    tbl2[0, j].set_text_props(color="white", fontweight="bold")
for i, (_, row) in enumerate(kpi_df.iterrows(), start=1):
    c = CAT_COLS.get(row["categoria"], AZUL)
    tbl2[i, 0].set_facecolor(c)
    tbl2[i, 0].set_text_props(color="white", fontsize=7)
    for j in range(1, len(kpi_col_labels)):
        tbl2[i, j].set_facecolor("#FDFEFE" if i % 2 == 0 else "#EBF5FB")
ax2.set_title("Framework de KPIs — Métricas de Seguimiento Estratégico",
              fontsize=11, fontweight="bold", color=AZUL, pad=8)

plt.savefig(OUTPUTS_DIR / "04_estrategia_kpis.png",
            dpi=150, bbox_inches="tight", facecolor="#F2F3F4")
plt.close()
print("    ✅ outputs/04_estrategia_kpis.png")
print("    ✅ outputs/estrategia_segmentos.csv")
print("    ✅ outputs/kpi_framework.csv")
print("\n[04] ✔ Script completado.\n")
