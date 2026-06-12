"""
=============================================================
SCRIPT 03 — MODELO ANALÍTICO: SMART PRICING
Proyecto  : Analista de Datos – Mercadeo Parques
Metodología: CRISP-DM | Fase 4 — Modelado
Entrada   : outputs/data_clean.parquet
            outputs/rfm.parquet
Salidas   : outputs/rfm_con_precio.parquet
            outputs/pricing_tabla.csv
            outputs/03_smart_pricing.png
=============================================================

FUNDAMENTACIÓN DEL MODELO:
  INSIGHT 1 · Jóvenes 19-25 pagan el precio unitario más
    alto ($7,363 COP) pero tienen la tasa de recurrencia
    más baja (5.6%). Reducir su barrera de entrada con
    descuento de primer acceso incrementa captación.

  INSIGHT 2 · Correlación precio-frecuencia r = -0.91:
    cuanto más visitas, menor precio paga el usuario.
    La estructura actual no tiene un mecanismo formal
    de descuento progresivo. El smart pricing lo formaliza
    como incentivo para alcanzar el umbral de 3 visitas.

ESTRUCTURA DEL MODELO:
  Visita 1  →  precio base – 10%   (incentivo de entrada)
  Visita 2  →  precio base –  8%   (mantener el momentum)
  Visita 3  →  precio base – 15%   (umbral de recurrencia)
  Visita 4+ →  precio base – 20%   (fidelización)
  Segmento Joven 19-25 → +5% de descuento adicional
  Tope máximo de descuento: 30%
"""
import sys, io
if sys.stdout.encoding and sys.stdout.encoding.lower() != 'utf-8':
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8', errors='replace')


import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
import matplotlib.ticker as mticker
import matplotlib.patches as mpatches
from scipy import stats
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
print("\n[03] Cargando datos...")
df  = pd.read_parquet(OUTPUTS_DIR / "data_clean.parquet")
rfm = pd.read_parquet(OUTPUTS_DIR / "rfm.parquet")

PRECIO_BASE      = 4_700   # mediana observada de valor_neto (visitas pagas)
PRECIO_NOCTURNO  = 9_186   # promedio paquete nocturno (dato real del dataset)
SEGMENTO_JOVEN   = "Joven (19-25)"

# ─────────────────────────────────────────────
# 2. ANÁLISIS DE ELASTICIDAD PRECIO-FRECUENCIA
# ─────────────────────────────────────────────
print("[03] Analizando elasticidad precio-frecuencia...")

freq_price = (
    rfm.groupby("frecuencia")
    .agg(precio_prom=("valor_medio", "mean"), n_usuarios=("code_anon", "count"))
    .reset_index()
)
freq_price = freq_price[freq_price["frecuencia"].between(1, 15)]

slope, intercept, r_val, p_val, _ = stats.linregress(
    freq_price["frecuencia"], freq_price["precio_prom"]
)
corr = r_val

print(f"    Correlación precio-frecuencia (r): {corr:.3f}")
print(f"    Por cada visita adicional el precio cae: ${abs(slope):,.0f} COP")
print(f"    p-valor: {p_val:.4f}  ({'significativo' if p_val < 0.05 else 'no significativo'})")

# ─────────────────────────────────────────────
# 3. FUNCIÓN DE SMART PRICING
# ─────────────────────────────────────────────
print("[03] Calculando precios smart por usuario...")

DTO_ESCALONADO   = {1: 0.10, 2: 0.08, 3: 0.15}
DTO_RECURRENTE   = 0.20
DTO_JOVEN_EXTRA  = 0.05
TOPE_DTO         = 0.30


def smart_price(frecuencia, segmento_edad, precio_base=PRECIO_BASE):
    f          = min(int(frecuencia), 4)
    dto_freq   = DTO_ESCALONADO.get(f, DTO_RECURRENTE)
    dto_seg    = DTO_JOVEN_EXTRA if segmento_edad == SEGMENTO_JOVEN else 0.0
    dto_total  = min(dto_freq + dto_seg, TOPE_DTO)
    precio_final = round(precio_base * (1 - dto_total) / 100) * 100
    return precio_final, dto_total


rfm[["precio_smart", "dto_pct"]] = rfm.apply(
    lambda r: pd.Series(smart_price(r["frecuencia"], str(r["segmento_edad"]))), axis=1
)
rfm["ahorro_usuario"]     = PRECIO_BASE - rfm["precio_smart"]
rfm["ingreso_proyectado"] = rfm["precio_smart"] * rfm["frecuencia"]

# ─────────────────────────────────────────────
# 4. TABLA DE ESTRUCTURA DE PRECIOS
# ─────────────────────────────────────────────
filas_tabla = []
for f in range(1, 6):
    for es_joven in [False, True]:
        seg = SEGMENTO_JOVEN if es_joven else "Otros segmentos"
        p, dto = smart_price(f, SEGMENTO_JOVEN if es_joven else "Adulto (36-50)")
        filas_tabla.append({
            "visita_nro":     f if f < 5 else "4+",
            "segmento":       seg,
            "precio_regular": PRECIO_BASE,
            "descuento_pct":  f"{dto*100:.0f}%",
            "precio_smart":   p,
            "ahorro_cop":     PRECIO_BASE - p,
        })
pricing_tabla = pd.DataFrame(filas_tabla)
pricing_tabla.to_csv(OUTPUTS_DIR / "pricing_tabla.csv", index=False)

print("\n  Estructura Smart Pricing:")
print(
    pricing_tabla[pricing_tabla["segmento"] == "Otros segmentos"][
        ["visita_nro", "precio_regular", "descuento_pct", "precio_smart", "ahorro_cop"]
    ].to_string(index=False)
)

# ─────────────────────────────────────────────
# 5. SIMULACIÓN DE IMPACTO EN INGRESOS
# ─────────────────────────────────────────────
print("\n[03] Simulando impacto financiero...")

n_puente    = (rfm["frecuencia"] == 2).sum()
n_en_riesgo = (rfm["rfm_label"] == "En Riesgo").sum()

escenarios = {
    "Conservador (10%)": 0.10,
    "Moderado    (20%)": 0.20,
    "Optimista   (35%)": 0.35,
}
print("\n  Impacto proyectado (6 meses):")
print(f"  {'Escenario':<25} {'Nuevos recurrentes':>18} {'Ingreso adicional':>18}")
print("  " + "─" * 63)
for esc, tasa in escenarios.items():
    conv        = int(n_puente * tasa)
    ingreso_add = conv * PRECIO_BASE * 1
    reactiv     = int(n_en_riesgo * tasa * 0.5)
    ingreso_react = reactiv * PRECIO_BASE * 0.80
    total_ingreso = ingreso_add + ingreso_react
    print(f"  {esc:<25} {conv:>18,} {total_ingreso:>17,.0f} COP")

# ─────────────────────────────────────────────
# 6. VISUALIZACIONES
# ─────────────────────────────────────────────
print("\n[03] Generando visualizaciones Smart Pricing...")

AZUL    = "#1B4F72"
ROJO    = "#C0392B"
VERDE   = "#1E8449"
NARANJA = "#D68910"
GRIS    = "#BDC3C7"
AZUL_CL = "#2980B9"

plt.rcParams.update({
    "font.family": "DejaVu Sans",
    "axes.spines.top": False,
    "axes.spines.right": False,
    "axes.titlesize": 11,
    "axes.titleweight": "bold",
})

fig, axes = plt.subplots(2, 3, figsize=(18, 11))
fig.suptitle("Modelo Smart Pricing — Insights & Estructura de Incentivos",
             fontsize=15, fontweight="bold", color=AZUL, y=1.01)

_labels_edad = ["Niño (0-12)", "Adolescente (13-18)", "Joven (19-25)",
                "Adulto Joven (26-35)", "Adulto (36-50)",
                "Adulto Mayor (51-65)", "Senior (65+)"]

# ── 6.1 INSIGHT 2 — Elasticidad precio-frecuencia
ax = axes[0, 0]
ax.scatter(freq_price["frecuencia"], freq_price["precio_prom"],
           s=freq_price["n_usuarios"] / 200 + 20,
           color=AZUL, alpha=0.8, zorder=3, label="Precio observado")
xp = np.linspace(1, 15, 100)
ax.plot(xp, intercept + slope * xp, color=ROJO, lw=2, ls="--",
        label=f"Tendencia  r={corr:.2f}")
ax.axvline(3, color=VERDE, lw=1.5, ls=":", label="Umbral 3 visitas")
ax.set_title("INSIGHT 2 · Elasticidad Precio-Frecuencia\n(mayor frecuencia → menor precio pagado)")
ax.set_xlabel("Nº de Visitas del Usuario")
ax.set_ylabel("Precio Promedio (COP)")
ax.yaxis.set_major_formatter(mticker.FuncFormatter(lambda v, _: f"${v:,.0f}"))
ax.legend(fontsize=8)

# ── 6.2 INSIGHT 1 — Valor vs Recurrencia por segmento
ax  = axes[0, 1]
ax2 = ax.twinx()
seg_ag = (
    rfm.groupby("segmento_edad", observed=True)
    .agg(pct_rec=("es_recurrente", "mean"), avg_val=("valor_medio", "mean"))
    .reindex(_labels_edad).reset_index()
)
seg_ag["pct_rec"] *= 100
x = np.arange(len(seg_ag))
w = 0.35
col_barra = [NARANJA if s == SEGMENTO_JOVEN else AZUL
             for s in seg_ag["segmento_edad"].astype(str)]
ax.bar(x - w / 2, seg_ag["pct_rec"], w, color=col_barra, label="% Recurrentes")
ax2.bar(x + w / 2, seg_ag["avg_val"], w, color=GRIS, label="Valor Prom.", alpha=0.8)
ax2.bar(x[[_labels_edad.index(SEGMENTO_JOVEN)]] + w / 2,
        seg_ag.loc[seg_ag["segmento_edad"] == SEGMENTO_JOVEN, "avg_val"],
        w, color=ROJO, alpha=0.9)
ax.set_xticks(x)
ax.set_xticklabels([l.replace(" (", "\n(") for l in _labels_edad],
                   fontsize=7, rotation=30, ha="right")
ax.set_ylabel("% Recurrentes", color=AZUL)
ax2.set_ylabel("Valor Promedio COP", color=AZUL)
ax2.yaxis.set_major_formatter(mticker.FuncFormatter(lambda v, _: f"${v:,.0f}"))
ax.set_title("INSIGHT 1 · Alto Valor + Baja Recurrencia\n(naranja/rojo = Jóvenes 19-25)")
leyenda = [mpatches.Patch(color=AZUL,   label="% Recurrentes"),
           mpatches.Patch(color=GRIS,   label="Valor Prom."),
           mpatches.Patch(color=NARANJA, label="Joven 19-25")]
ax.legend(handles=leyenda, fontsize=7, loc="upper right")

# ── 6.3 Estructura de precios escalonada
ax = axes[0, 2]
labels_vis  = ["1ª Visita\n–10%", "2ª Visita\n–8%", "3ª Visita\n–15%", "4ª+ Visita\n–20%"]
precios_std = [PRECIO_BASE * (1 - d) for d in [0.10, 0.08, 0.15, 0.20]]
precios_jov = [min(PRECIO_BASE * (1 - d - 0.05), PRECIO_BASE * 0.70)
               for d in [0.10, 0.08, 0.15, 0.20]]
x = np.arange(4)
w = 0.3
ax.bar(x - w / 2, [PRECIO_BASE] * 4, w, color=GRIS,   label="Precio regular")
b2 = ax.bar(x,          precios_std,      w, color=AZUL,   label="Smart price general")
ax.bar(x + w / 2, precios_jov,      w, color=NARANJA, label="Smart price Joven 19-25")
ax.axhline(PRECIO_BASE, color=ROJO, lw=1.5, ls="--", label=f"Base: ${PRECIO_BASE:,}")
ax.set_xticks(x)
ax.set_xticklabels(labels_vis, fontsize=9)
ax.set_title("Estructura Escalonada de Smart Pricing\npor Número de Visita")
ax.set_ylabel("Precio Final (COP)")
ax.yaxis.set_major_formatter(mticker.FuncFormatter(lambda v, _: f"${v:,.0f}"))
ax.legend(fontsize=7)
for bar, precio in zip(b2, precios_std):
    ax.text(bar.get_x() + bar.get_width() / 2, precio - 200,
            f"${precio:,.0f}", ha="center", va="top",
            fontsize=7, color="white", fontweight="bold")

# ── 6.4 Distribución de descuentos aplicados
ax = axes[1, 0]
dto_dist   = rfm["dto_pct"].value_counts().sort_index()
dto_labels = [f"{int(d*100)}%" for d in dto_dist.index]
cols_dto   = [AZUL if d < 0.20 else NARANJA if d == 0.20 else ROJO for d in dto_dist.index]
bars = ax.bar(dto_labels, dto_dist.values, color=cols_dto)
ax.set_title("Usuarios por Nivel de Descuento Aplicado")
ax.set_xlabel("Descuento (%)")
ax.set_ylabel("Nº de Usuarios")
ax.yaxis.set_major_formatter(mticker.FuncFormatter(lambda v, _: f"{v:,.0f}"))
ax.bar_label(bars, fmt="{:,.0f}", fontsize=8, padding=3)

# ── 6.5 Impacto financiero por escenario
ax = axes[1, 1]
esc_labels  = ["Conservador\n10%", "Moderado\n20%", "Optimista\n35%"]
tasas_esc   = [0.10, 0.20, 0.35]
ingresos_esc = []
for tasa in tasas_esc:
    conv  = int(n_puente * tasa) * PRECIO_BASE
    react = int(n_en_riesgo * tasa * 0.5) * int(PRECIO_BASE * 0.80)
    ingresos_esc.append(conv + react)
bars = ax.bar(esc_labels, ingresos_esc, color=[VERDE, AZUL, NARANJA], width=0.5)
ax.set_title("Impacto en Ingresos por Escenario de Conversión\n(6 meses, segmento puente + reactivados)")
ax.set_ylabel("Ingreso Adicional (COP)")
ax.yaxis.set_major_formatter(mticker.FuncFormatter(lambda v, _: f"${v/1e6:.1f}M"))
ax.bar_label(bars, labels=[f"${v/1e6:.1f}M" for v in ingresos_esc],
             fontsize=10, padding=5, fontweight="bold")

# ── 6.6 Texto explicativo del modelo
ax = axes[1, 2]
ax.axis("off")
texto_modelo = (
    "¿CÓMO CONTRIBUYE EL SMART PRICING?\n"
    "─────────────────────────────────\n\n"
    "ATRACCIÓN DE NUEVOS USUARIOS\n"
    "• Descuento 10% en 1ª visita reduce\n"
    "  la barrera económica de entrada.\n"
    "• Segmento Joven 19-25 recibe –15%\n"
    "  (mayor valor potencial de largo plazo).\n"
    "• Comunicación digital de precios\n"
    "  diferenciados activa el canal digital.\n\n"
    "INCREMENTO EN FRECUENCIA DE VISITA\n"
    "• Descuento progresivo 2ª→3ª visita\n"
    "  crea un 'efecto escalera' que empuja\n"
    "  al usuario al umbral de recurrencia.\n"
    "• 56,899 usuarios con 2 visitas son el\n"
    "  segmento puente accionable inmediato.\n"
    "• El precio más bajo en la 3ª visita\n"
    "  activa la recurrencia como hábito."
)
ax.text(0.05, 0.97, texto_modelo, transform=ax.transAxes,
        fontsize=9, va="top", ha="left",
        bbox=dict(boxstyle="round,pad=0.6", facecolor="#EBF5FB",
                  edgecolor=AZUL, linewidth=1.5),
        fontfamily="DejaVu Sans")

plt.tight_layout()
plt.savefig(OUTPUTS_DIR / "03_smart_pricing.png", dpi=150, bbox_inches="tight")
plt.close()
print("    ✅ outputs/03_smart_pricing.png")

# ─────────────────────────────────────────────
# 7. GUARDAR RFM CON PRECIOS
# ─────────────────────────────────────────────
rfm.to_parquet(OUTPUTS_DIR / "rfm_con_precio.parquet", index=False)
print("    ✅ outputs/rfm_con_precio.parquet")
print("    ✅ outputs/pricing_tabla.csv")
print("\n[03] ✔ Script completado.\n")
