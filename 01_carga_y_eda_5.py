"""
=============================================================
SCRIPT 01 — CARGA, LIMPIEZA Y ENTENDIMIENTO DE DATOS
Proyecto  : Analista de Datos – Mercadeo Parques
Metodología: CRISP-DM | Fases 1 y 2
Entradas  : usos_parques_2024_2025.csv
            usos_parques_2024_2025_2.csv
            codigos_sedes_producto.xlsx
Salidas   : outputs/data_clean.parquet
            outputs/eda_summary.csv
            outputs/01_eda.png
=============================================================
"""
import sys, io
if sys.stdout.encoding and sys.stdout.encoding.lower() != 'utf-8':
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8', errors='replace')


import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
import matplotlib.ticker as mticker
import warnings
import os
from pathlib import Path

warnings.filterwarnings("ignore")

# ── Rutas robustas: todo relativo al directorio donde vive este script ──────
SCRIPT_DIR  = Path(__file__).resolve().parent
OUTPUTS_DIR = SCRIPT_DIR / "outputs"
OUTPUTS_DIR.mkdir(exist_ok=True)

BASE = SCRIPT_DIR   # carpeta del proyecto (donde están los CSV y el xlsx)

# ─────────────────────────────────────────────
# 1. CARGA
# ─────────────────────────────────────────────
print("\n[01] Cargando datasets...")

df1 = pd.read_csv(BASE / "usos_parques_2024_2025.csv")
df2 = pd.read_csv(BASE / "usos_parques_2024_2025.2.csv")
df  = pd.concat([df1, df2], ignore_index=True)

sedes     = pd.read_excel(BASE / "codigos_sedes_producto.xlsx", sheet_name="Sedes")
productos = pd.read_excel(BASE / "codigos_sedes_producto.xlsx", sheet_name="Productos")

print(f"    usos_parques_2024_2025   : {len(df1):>7,} registros")
print(f"    usos_parques_2024_2025_2 : {len(df2):>7,} registros")
print(f"    Total combinado          : {len(df):>7,} registros")
print(f"    Sedes catálogo           : {len(sedes)} parques")
print(f"    Productos catálogo       : {len(productos)} productos")

# ─────────────────────────────────────────────
# 2. LIMPIEZA
# ─────────────────────────────────────────────
print("\n[01] Limpiando y normalizando...")

# Fechas
df["fecha"]           = pd.to_datetime(df["fecha"],           dayfirst=True, errors="coerce")
df["fechanacimiento"] = pd.to_datetime(df["fechanacimiento"], dayfirst=True, errors="coerce")

# Normalizar strings: strip + título/mayúscula
df["tarifa"]     = df["tarifa"].str.strip().str.upper()
df["tipo_venta"] = df["tipo_venta"].str.strip().str.capitalize()
df["genero"]     = df["genero"].str.strip().str.capitalize()

# Derivados de fecha
df["year"]  = df["fecha"].dt.year
df["month"] = df["fecha"].dt.month
df["dow"]   = df["fecha"].dt.dayofweek          # 0=Lun … 6=Dom
df["edad"]  = (df["fecha"] - df["fechanacimiento"]).dt.days / 365.25

# Eliminar edades imposibles (< 0 o > 110)
df.loc[(df["edad"] < 0) | (df["edad"] > 110), "edad"] = np.nan

# Joins con catálogos
df = df.merge(sedes,     on="codsede",     how="left")
df = df.merge(productos, on="codproducto", how="left")

# Segmento etario
_bins   = [0, 12, 18, 25, 35, 50, 65, 110]
_labels = ["Niño (0-12)", "Adolescente (13-18)", "Joven (19-25)",
           "Adulto Joven (26-35)", "Adulto (36-50)",
           "Adulto Mayor (51-65)", "Senior (65+)"]
df["segmento_edad"] = pd.cut(df["edad"], bins=_bins, labels=_labels)

# ─────────────────────────────────────────────
# 3. ESTADÍSTICAS CLAVE
# ─────────────────────────────────────────────
u24 = set(df[df["year"] == 2024]["code_anon"])
u25 = set(df[df["year"] == 2025]["code_anon"])
retenidos = u24 & u25
perdidos  = u24 - u25
nuevos    = u25 - u24

freq_usr = df.groupby("code_anon")["fecha"].count()

print("\n" + "═" * 55)
print("  RESUMEN — ENTENDIMIENTO DE DATOS")
print("═" * 55)
print(f"  Total registros          : {len(df):>8,}")
print(f"  Usuarios únicos          : {df['code_anon'].nunique():>8,}")
print(f"  Periodo                  : {df['fecha'].min().date()} → {df['fecha'].max().date()}")
print(f"  Parques activos          : {df['sede'].nunique()}")
print(f"  Productos activos        : {df['strdescripcionproducto'].nunique()}")
print(f"  Visitas gratuitas        : {(df['valor_neto'] == 0).mean() * 100:>7.1f}%")
print(f"  Valor neto promedio      : ${df['valor_neto'].mean():>8,.0f} COP")
print("─" * 55)
print(f"  Usuarios 2024            : {len(u24):>8,}")
print(f"  Usuarios 2025            : {len(u25):>8,}")
print(f"  ↺ Retenidos (ambos años) : {len(retenidos):>8,}  ({len(retenidos)/len(u24)*100:.1f}%)")
print(f"  ✗ Perdidos (solo 2024)  : {len(perdidos):>8,}")
print(f"  ✦ Nuevos (solo 2025)    : {len(nuevos):>8,}")
print("─" * 55)
print(f"  Mediana visitas/usuario  : {freq_usr.median():.0f}")
print(f"  % usuarios con 1 visita  : {(freq_usr == 1).mean() * 100:>7.1f}%")
print(f"  % usuarios con ≥3 visitas: {(freq_usr >= 3).mean() * 100:>7.1f}%")
print(f"  Usuarios con 2 visitas   : {(freq_usr == 2).sum():>8,}  ← segmento puente")
print("═" * 55)

# Guardar resumen
summary = pd.DataFrame({
    "metrica": [
        "total_registros", "usuarios_unicos", "tasa_retencion_pct",
        "usuarios_perdidos", "usuarios_nuevos", "pct_1_visita",
        "pct_3_mas_visitas", "usuarios_puente_2v"
    ],
    "valor": [
        len(df), df["code_anon"].nunique(),
        round(len(retenidos) / len(u24) * 100, 2),
        len(perdidos), len(nuevos),
        round((freq_usr == 1).mean() * 100, 2),
        round((freq_usr >= 3).mean() * 100, 2),
        int((freq_usr == 2).sum())
    ]
})
summary.to_csv(OUTPUTS_DIR / "eda_summary.csv", index=False)

# ─────────────────────────────────────────────
# 4. VISUALIZACIONES EDA
# ─────────────────────────────────────────────
print("\n[01] Generando visualizaciones EDA...")

plt.rcParams.update({
    "font.family": "DejaVu Sans",
    "axes.spines.top": False,
    "axes.spines.right": False,
    "axes.titlesize": 11,
    "axes.titleweight": "bold"
})

AZUL    = "#1B4F72"
ROJO    = "#C0392B"
VERDE   = "#1E8449"
NARANJA = "#D68910"
GRIS    = "#BDC3C7"

fig, axes = plt.subplots(2, 3, figsize=(17, 10))
fig.suptitle("EDA — Comportamiento de Asistencia a Parques 2024-2025",
             fontsize=15, fontweight="bold", color=AZUL, y=1.01)

meses_es = ["Ene","Feb","Mar","Abr","May","Jun",
            "Jul","Ago","Sep","Oct","Nov","Dic"]

# ── 4.1 Tendencia mensual de visitas ─────────────────────────
ax = axes[0, 0]
monthly = df.groupby(["year", "month"])["code_anon"].count().reset_index()
monthly.columns = ["year", "month", "visitas"]
for yr, col, ls in [(2024, AZUL, "-"), (2025, ROJO, "--")]:
    sub = (monthly[monthly["year"] == yr]
           .set_index("month")["visitas"]
           .reindex(range(1, 13)))
    ax.plot(range(1, 13), sub.values, marker="o", lw=2.5,
            color=col, linestyle=ls, label=str(int(yr)), markersize=5)
ax.set_xticks(range(1, 13))
ax.set_xticklabels(meses_es, fontsize=8)
ax.set_title("Visitas Mensuales por Año")
ax.set_ylabel("Visitas")
ax.legend(fontsize=9)
ax.yaxis.set_major_formatter(mticker.FuncFormatter(lambda x, _: f"{x:,.0f}"))

# ── 4.2 Flujo de usuarios interanual ─────────────────────────
ax = axes[0, 1]
cats = ["Usuarios\n2024", "Retenidos\n2025", "Nuevos\n2025", "Perdidos"]
vals = [len(u24), len(retenidos), len(nuevos), len(perdidos)]
cols = [AZUL, VERDE, "#2980B9", ROJO]
bars = ax.bar(cats, vals, color=cols, width=0.55)
ax.set_title("Flujo de Usuarios 2024 → 2025")
ax.yaxis.set_major_formatter(mticker.FuncFormatter(lambda x, _: f"{x:,.0f}"))
ax.bar_label(bars, fmt="{:,.0f}", fontsize=9, padding=3)

# ── 4.3 Distribución de frecuencia de visitas ─────────────────
ax = axes[0, 2]
freq_dist = freq_usr.value_counts().sort_index().head(10)
bar_cols = [ROJO if i == 0 else AZUL for i in range(len(freq_dist))]
bars = ax.bar(freq_dist.index.astype(str), freq_dist.values, color=bar_cols)
ax.set_title("Distribución de Frecuencia de Visitas\n(rojo = 1 sola visita)")
ax.set_xlabel("Nº de Visitas por Usuario")
ax.set_ylabel("Usuarios")
ax.yaxis.set_major_formatter(mticker.FuncFormatter(lambda x, _: f"{x:,.0f}"))
ax.bar_label(bars, fmt="{:,.0f}", fontsize=7, padding=2)

# ── 4.4 Retención por segmento etario ────────────────────────
ax = axes[1, 0]
seg_ret = []
for seg in _labels:
    sub = df[df["segmento_edad"] == seg]
    s24 = set(sub[sub["year"] == 2024]["code_anon"])
    s25 = set(sub[sub["year"] == 2025]["code_anon"])
    if s24:
        seg_ret.append({
            "segmento": seg,
            "retencion": len(s24 & s25) / len(s24) * 100,
            "n_2024": len(s24)
        })
sr = pd.DataFrame(seg_ret)
media_ret = sr["retencion"].mean()
col_bars = [ROJO if r < media_ret else VERDE for r in sr["retencion"]]
bars = ax.barh(sr["segmento"], sr["retencion"], color=col_bars)
ax.axvline(media_ret, color=AZUL, lw=1.5, ls="--",
           label=f"Media: {media_ret:.1f}%")
ax.set_title("Tasa de Retención por Segmento Etario")
ax.set_xlabel("% Retención 2024 → 2025")
ax.bar_label(bars, fmt="{:.1f}%", fontsize=8, padding=3)
ax.legend(fontsize=8)

# ── 4.5 Valor neto promedio por segmento etario ───────────────
ax = axes[1, 1]
seg_val = (df.groupby("segmento_edad", observed=True)["valor_neto"]
           .mean().reindex(_labels))
bars = ax.bar(range(len(_labels)), seg_val.values, color=AZUL)
idx_jov = _labels.index("Joven (19-25)")
bars[idx_jov].set_color(NARANJA)
ax.set_xticks(range(len(_labels)))
ax.set_xticklabels([l.split(" ")[0] + "\n" + " ".join(l.split(" ")[1:])
                    for l in _labels], fontsize=7)
ax.set_title("Valor Neto Promedio por Segmento Etario\n(naranja = mayor oportunidad)")
ax.set_ylabel("COP")
ax.yaxis.set_major_formatter(mticker.FuncFormatter(lambda x, _: f"${x:,.0f}"))
ax.bar_label(bars, fmt="${:,.0f}", fontsize=7, padding=2)

# ── 4.6 Visitas por día de semana ────────────────────────────
ax = axes[1, 2]
dias = ["Lun", "Mar", "Mié", "Jue", "Vie", "Sáb", "Dom"]
dow_counts = df["dow"].value_counts().sort_index()
col_dow = [VERDE if d >= 5 else AZUL for d in range(7)]
bars = ax.bar(dias, [dow_counts.get(d, 0) for d in range(7)], color=col_dow)
ax.set_title("Visitas por Día de la Semana\n(verde = fin de semana)")
ax.set_ylabel("Visitas")
ax.yaxis.set_major_formatter(mticker.FuncFormatter(lambda x, _: f"{x:,.0f}"))
ax.bar_label(bars, fmt="{:,.0f}", fontsize=7, padding=2, rotation=0)

plt.tight_layout()
plt.savefig(OUTPUTS_DIR / "01_eda.png", dpi=150, bbox_inches="tight")
plt.close()
print("    ✅ outputs/01_eda.png")

# ─────────────────────────────────────────────
# 5. GUARDAR DATOS LIMPIOS
# ─────────────────────────────────────────────
df.to_parquet(OUTPUTS_DIR / "data_clean.parquet", index=False)
print("    ✅ outputs/data_clean.parquet")
print("\n[01] ✔ Script completado.\n")
