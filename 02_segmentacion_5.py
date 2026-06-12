"""
=============================================================
SCRIPT 02 — SEGMENTACIÓN DE USUARIOS: RFM + K-MEANS
Proyecto  : Analista de Datos – Mercadeo Parques
Metodología: CRISP-DM | Fases 3 y 4
Entrada   : outputs/data_clean.parquet
Salidas   : outputs/rfm.parquet
            outputs/02_segmentacion.png
=============================================================

PROPÓSITO DE MERCADEO:
  Identificar y priorizar los segmentos de usuarios más
  relevantes a atraer, basándose en comportamientos
  observados y tendencias de pérdida de asistencia.

LÓGICA DE SEGMENTACIÓN:
  1. RFM (Recencia · Frecuencia · Valor Monetario)
     → Etiquetas de negocio interpretables por marketing
  2. K-Means (k=4) sobre variables RFM escaladas
     → Agrupamiento estadístico para descubrir patrones
     → Silhouette score para validar k óptimo
"""
import sys, io
if sys.stdout.encoding and sys.stdout.encoding.lower() != 'utf-8':
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8', errors='replace')


import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
import matplotlib.ticker as mticker
import matplotlib.patches as mpatches
from sklearn.preprocessing import StandardScaler
from sklearn.cluster import KMeans
from sklearn.decomposition import PCA
from sklearn.metrics import silhouette_score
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
print("\n[02] Cargando datos limpios...")
df = pd.read_parquet(OUTPUTS_DIR / "data_clean.parquet")
REF_DATE = pd.Timestamp("2025-11-01")   # fecha de corte para recencia

_labels_edad = ["Niño (0-12)", "Adolescente (13-18)", "Joven (19-25)",
                "Adulto Joven (26-35)", "Adulto (36-50)",
                "Adulto Mayor (51-65)", "Senior (65+)"]

# ─────────────────────────────────────────────
# 2. INGENIERÍA DE FEATURES RFM
# ─────────────────────────────────────────────
print("[02] Construyendo tabla RFM por usuario...")

rfm = df.groupby("code_anon").agg(
    ultima_visita  = ("fecha",       "max"),
    frecuencia     = ("fecha",       "count"),
    valor_medio    = ("valor_neto",  "mean"),
    valor_total    = ("valor_neto",  "sum"),
    genero         = ("genero",      "first"),
    edad_prom      = ("edad",        "mean"),
    n_sedes_visita = ("codsede",     "nunique"),
    visitas_2024   = ("year",        lambda x: (x == 2024).sum()),
    visitas_2025   = ("year",        lambda x: (x == 2025).sum()),
).reset_index()

rfm["recencia"]      = (REF_DATE - rfm["ultima_visita"]).dt.days
rfm["crecimiento"]   = rfm["visitas_2025"] - rfm["visitas_2024"]
rfm["es_recurrente"] = (rfm["frecuencia"] >= 3).astype(int)

# Segmento etario del usuario
_bins_e = [0, 12, 18, 25, 35, 50, 65, 110]
rfm["segmento_edad"] = pd.cut(
    rfm["edad_prom"], bins=_bins_e, labels=_labels_edad
)

# ─────────────────────────────────────────────
# 3. SCORES RFM (quintiles 1-5)
# ─────────────────────────────────────────────
print("[02] Calculando scores RFM...")

rfm["R"] = pd.qcut(rfm["recencia"],
                   5, labels=[5, 4, 3, 2, 1],
                   duplicates="drop").astype(float).fillna(3).astype(int)

rfm["F"] = pd.qcut(rfm["frecuencia"].rank(method="first"),
                   5, labels=[1, 2, 3, 4, 5]).astype(float).fillna(3).astype(int)

rfm["M"] = pd.qcut(rfm["valor_medio"].rank(method="first"),
                   5, labels=[1, 2, 3, 4, 5]).astype(float).fillna(3).astype(int)

rfm["rfm_score"] = rfm["R"] + rfm["F"] + rfm["M"]

# ─────────────────────────────────────────────
# 4. ETIQUETAS DE NEGOCIO RFM
# ─────────────────────────────────────────────
def etiqueta_rfm(row):
    r, f = row["R"], row["F"]
    if   r >= 4 and f >= 4:  return "Campeón"
    elif r >= 3 and f >= 3:  return "Cliente Leal"
    elif r >= 4 and f <= 2:  return "Nuevo Prometedor"
    elif r >= 3 and f == 2:  return "Potencial Recurrente"
    elif r <= 2 and f >= 3:  return "En Riesgo"
    elif r == 1 and f == 1:  return "Perdido"
    else:                     return "Ocasional"

rfm["rfm_label"] = rfm.apply(etiqueta_rfm, axis=1)

print("\n  Distribución de segmentos RFM:")
for label, n in rfm["rfm_label"].value_counts().items():
    pct = n / len(rfm) * 100
    print(f"    {label:<25}: {n:>7,}  ({pct:.1f}%)")

# ─────────────────────────────────────────────
# 5. CLUSTERING K-MEANS
# ─────────────────────────────────────────────
print("\n[02] Ejecutando K-Means (búsqueda k óptimo)...")

feats = ["recencia", "frecuencia", "valor_medio", "n_sedes_visita"]
X_raw = rfm[feats].fillna(0)
scaler = StandardScaler()
X_sc   = scaler.fit_transform(X_raw)

sil_scores = {}
for k in range(2, 7):
    km_tmp = KMeans(n_clusters=k, random_state=42, n_init=10, max_iter=200)
    labs   = km_tmp.fit_predict(X_sc)
    sil_scores[k] = silhouette_score(X_sc, labs, sample_size=20_000, random_state=42)
    print(f"    k={k}  silhouette={sil_scores[k]:.4f}")

K_OPT = max(sil_scores, key=sil_scores.get)
print(f"\n  → k óptimo = {K_OPT}  (silhouette={sil_scores[K_OPT]:.4f})")

km_final = KMeans(n_clusters=K_OPT, random_state=42, n_init=10, max_iter=300)
rfm["cluster"] = km_final.fit_predict(X_sc)

cp = rfm.groupby("cluster")[["recencia", "frecuencia", "valor_medio"]].mean()
_cluster_names = {
    cp["frecuencia"].idxmin(): "Visitante Esporádico",
    cp["frecuencia"].nlargest(2).index[1]: "Explorador Activo",
    cp["frecuencia"].nlargest(2).index[0]: "Usuario Fiel",
}
for c in range(K_OPT):
    if c not in _cluster_names:
        _cluster_names[c] = "Usuario Recurrente VIP"
rfm["cluster_label"] = rfm["cluster"].map(_cluster_names)

# ─────────────────────────────────────────────
# 6. SEGMENTOS PRIORITARIOS — MERCADEO
# ─────────────────────────────────────────────
SEGMENTOS_PRIO = ["Potencial Recurrente", "Nuevo Prometedor", "En Riesgo"]

print("\n" + "═" * 55)
print("  SEGMENTOS PRIORITARIOS PARA ATRACCIÓN")
print("═" * 55)
for seg in SEGMENTOS_PRIO:
    sub = rfm[rfm["rfm_label"] == seg]
    print(f"\n  ► {seg}  ({sub.shape[0]:,} usuarios)")
    print(f"    Recencia promedio   : {sub['recencia'].mean():.0f} días")
    print(f"    Frecuencia promedio : {sub['frecuencia'].mean():.2f} visitas")
    print(f"    Valor medio visita  : ${sub['valor_medio'].mean():,.0f} COP")
print("═" * 55)

# ─────────────────────────────────────────────
# 7. INSIGHTS CLAVE PARA MERCADEO
# ─────────────────────────────────────────────
jov = rfm[rfm["segmento_edad"] == "Joven (19-25)"]
print(f"""
  INSIGHT 1 — JÓVENES 19-25: mayor valor, menor retención
    • Valor medio por visita   : ${jov['valor_medio'].mean():,.0f} COP
    • % recurrentes            :  {jov['es_recurrente'].mean()*100:.1f}%
    → Segmento de alto potencial desaprovechado.

  INSIGHT 2 — CORRELACIÓN PRECIO ↔ FRECUENCIA
    • 1 visita  → precio prom. : ${rfm[rfm['frecuencia']==1]['valor_medio'].mean():,.0f} COP
    • ≥3 visitas → precio prom.: ${rfm[rfm['frecuencia']>=3]['valor_medio'].mean():,.0f} COP
    → La frecuencia cae cuando el precio no tiene incentivo
      de recurrencia; validación del modelo smart pricing.
""")

# ─────────────────────────────────────────────
# 8. VISUALIZACIONES
# ─────────────────────────────────────────────
print("[02] Generando visualizaciones de segmentación...")

AZUL    = "#1B4F72"
ROJO    = "#C0392B"
VERDE   = "#1E8449"
NARANJA = "#D68910"
GRIS    = "#BDC3C7"
PAL7    = [AZUL, "#2980B9", ROJO, NARANJA, "#8E44AD", VERDE, "#16A085"]

plt.rcParams.update({
    "font.family": "DejaVu Sans",
    "axes.spines.top": False,
    "axes.spines.right": False,
    "axes.titlesize": 11,
    "axes.titleweight": "bold"
})

fig, axes = plt.subplots(2, 3, figsize=(18, 11))
fig.suptitle("Segmentación RFM + K-Means — Oportunidades de Mercadeo",
             fontsize=15, fontweight="bold", color=AZUL, y=1.01)

# ── 8.1 Silhouette scores
ax = axes[0, 0]
ks   = list(sil_scores.keys())
sils = list(sil_scores.values())
bars = ax.bar(ks, sils, color=[VERDE if k == K_OPT else GRIS for k in ks], width=0.5)
ax.set_title(f"Silhouette Score por K\n(k óptimo = {K_OPT})")
ax.set_xlabel("Número de Clusters (k)")
ax.set_ylabel("Silhouette Score")
ax.bar_label(bars, fmt="{:.3f}", fontsize=9, padding=3)

# ── 8.2 Segmentos RFM — distribución
ax = axes[0, 1]
rfm_cnt = rfm["rfm_label"].value_counts()
ax.pie(rfm_cnt.values, labels=rfm_cnt.index, autopct="%1.1f%%",
       colors=PAL7[:len(rfm_cnt)], startangle=90,
       textprops={"fontsize": 8}, pctdistance=0.78)
ax.set_title("Distribución de Segmentos RFM")

# ── 8.3 Clusters K-Means en espacio PCA 2D
ax = axes[0, 2]
pca = PCA(n_components=2, random_state=42)
sample_idx = np.random.choice(len(rfm), size=min(8000, len(rfm)), replace=False)
X_pca = pca.fit_transform(X_sc[sample_idx])
c_labs = rfm["cluster"].values[sample_idx]
c_cols = [PAL7[c % len(PAL7)] for c in c_labs]
ax.scatter(X_pca[:, 0], X_pca[:, 1], c=c_cols, alpha=0.35, s=8)
handles = [mpatches.Patch(color=PAL7[c], label=_cluster_names[c])
           for c in range(K_OPT)]
ax.legend(handles=handles, fontsize=7, loc="upper right")
ax.set_title(f"Clusters K-Means (k={K_OPT}) — PCA 2D")
ax.set_xlabel(f"PC1  ({pca.explained_variance_ratio_[0]*100:.0f}% varianza)")
ax.set_ylabel(f"PC2  ({pca.explained_variance_ratio_[1]*100:.0f}% varianza)")

# ── 8.4 Recurrencia y valor por segmento etario
ax  = axes[1, 0]
ax2 = ax.twinx()
seg_agg = (rfm.groupby("segmento_edad", observed=True)
           .agg(pct_rec=("es_recurrente","mean"),
                avg_val=("valor_medio","mean"))
           .reindex(_labels_edad).reset_index())
seg_agg["pct_rec"] *= 100
x = np.arange(len(seg_agg))
w = 0.35
ax.bar(x - w/2,  seg_agg["pct_rec"], w, label="% Recurrentes", color=AZUL)
ax2.bar(x + w/2, seg_agg["avg_val"], w, label="Valor Prom.",   color=NARANJA, alpha=0.8)
ax.set_xticks(x)
ax.set_xticklabels([l.replace(" (", "\n(") for l in _labels_edad],
                   fontsize=7, rotation=30, ha="right")
ax.set_ylabel("% Recurrentes", color=AZUL)
ax2.set_ylabel("Valor Promedio COP", color=NARANJA)
ax2.yaxis.set_major_formatter(mticker.FuncFormatter(lambda v, _: f"${v:,.0f}"))
ax.set_title("INSIGHT 1 · Recurrencia vs Valor por Segmento Etario")
lines = [mpatches.Patch(color=AZUL, label="% Recurrentes"),
         mpatches.Patch(color=NARANJA, label="Valor Prom.")]
ax.legend(handles=lines, fontsize=8, loc="upper right")

# ── 8.5 Perfil de clusters
ax = axes[1, 1]
cp_plot = (rfm.groupby("cluster_label")[["recencia","frecuencia","valor_medio"]]
           .mean().reset_index())
cp_plot_m = cp_plot.melt(id_vars="cluster_label", var_name="Métrica", value_name="Valor")
for met in ["recencia","frecuencia","valor_medio"]:
    mn, mx = cp_plot_m.loc[cp_plot_m["Métrica"]==met,"Valor"].agg(["min","max"])
    cp_plot_m.loc[cp_plot_m["Métrica"]==met,"Valor_norm"] = (
        (cp_plot_m.loc[cp_plot_m["Métrica"]==met,"Valor"] - mn) / (mx - mn + 1e-9)
    )
etiquetas_cl = sorted(cp_plot["cluster_label"].unique())
metricas = ["recencia", "frecuencia", "valor_medio"]
x_cl = np.arange(len(metricas))
w_cl = 0.2
for i, cl in enumerate(etiquetas_cl):
    sub = cp_plot_m[cp_plot_m["cluster_label"] == cl].set_index("Métrica")["Valor_norm"]
    vals = [sub.get(m, 0) for m in metricas]
    ax.bar(x_cl + i*w_cl, vals, w_cl, label=cl, color=PAL7[i])
ax.set_xticks(x_cl + w_cl*(len(etiquetas_cl)-1)/2)
ax.set_xticklabels(["Recencia\n(norm)", "Frecuencia\n(norm)", "Valor\n(norm)"], fontsize=9)
ax.set_title("Perfil Normalizado de Clusters K-Means")
ax.set_ylabel("Valor Normalizado [0-1]")
ax.legend(fontsize=7)

# ── 8.6 Segmentos prioritarios
ax = axes[1, 2]
PRIO_COLS = {
    "Potencial Recurrente": ROJO,
    "Nuevo Prometedor":     NARANJA,
    "En Riesgo":            "#8E44AD",
    "Campeón":              VERDE,
    "Cliente Leal":         AZUL,
}
rfm_top = rfm["rfm_label"].value_counts().reset_index()
rfm_top.columns = ["segmento","n"]
rfm_top["color"] = rfm_top["segmento"].map(PRIO_COLS).fillna(GRIS)
rfm_top = rfm_top.sort_values("n")
bars = ax.barh(rfm_top["segmento"], rfm_top["n"], color=rfm_top["color"].values)
ax.set_title("Tamaño de Segmentos RFM\n(rojo/naranja/morado = acción prioritaria)")
ax.xaxis.set_major_formatter(mticker.FuncFormatter(lambda x, _: f"{x:,.0f}"))
ax.bar_label(bars, fmt="{:,.0f}", fontsize=8, padding=3)

plt.tight_layout()
plt.savefig(OUTPUTS_DIR / "02_segmentacion.png", dpi=150, bbox_inches="tight")
plt.close()
print("    ✅ outputs/02_segmentacion.png")

# ─────────────────────────────────────────────
# 9. GUARDAR RFM
# ─────────────────────────────────────────────
rfm.to_parquet(OUTPUTS_DIR / "rfm.parquet", index=False)
print("    ✅ outputs/rfm.parquet")
print("\n[02] ✔ Script completado.\n")
