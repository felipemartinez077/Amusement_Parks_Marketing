"""
=============================================================
SCRIPT 05 — TABLERO STREAMLIT: SMART PRICING PARQUES
Proyecto  : Analista de Datos – Mercadeo Parques
Ejecutar  : streamlit run 05_streamlit_app.py

Tablero dividido en 4 secciones:
  1. Tendencias de Asistencia
  2. Segmentación RFM + Clusters
  3. Simulador Smart Pricing
  4. Estrategia y KPIs
=============================================================
"""

import streamlit as st
import pandas as pd
import numpy as np
import plotly.express as px
import plotly.graph_objects as go
from plotly.subplots import make_subplots
import os
import warnings

warnings.filterwarnings("ignore")

# ─────────────────────────────────────────────
# CONFIGURACIÓN DE PÁGINA
# ─────────────────────────────────────────────
st.set_page_config(
    page_title="Smart Pricing – Parques",
    page_icon="🏞️",
    layout="wide",
    initial_sidebar_state="expanded",
)

# Paleta corporativa
C_AZUL = "#1B4F72"
C_ROJO = "#C0392B"
C_VERDE = "#1E8449"
C_NARANJA = "#D68910"
C_MORADO = "#6C3483"
C_GRIS = "#BDC3C7"

# CSS personalizado
st.markdown(
    f"""
<style>
  /* ── KPI cards ─────────────────────────────── */
  .kpi-card {{
    background: white;
    border-radius: 10px;
    padding: 18px 12px;
    text-align: center;
    box-shadow: 0 2px 8px rgba(0,0,0,0.07);
    border-top: 4px solid {C_AZUL};
  }}
  .kpi-val  {{ font-size: 2rem;  font-weight: 800; color: {C_AZUL}; margin: 0; }}
  .kpi-lab  {{ font-size: 0.82rem; color: #555; margin-top: 4px; }}
  .kpi-sub  {{ font-size: 0.75rem; color: {C_ROJO}; font-weight: 600; margin-top: 2px; }}
  .kpi-ok   {{ color: {C_VERDE}; }}

  /* ── Sidebar: fondo y texto legible en negro ─ */
  section[data-testid="stSidebar"] {{
    background: #EBF5FB;
  }}

  /* Títulos del sidebar (## y ###) */
  section[data-testid="stSidebar"] h1,
  section[data-testid="stSidebar"] h2,
  section[data-testid="stSidebar"] h3,
  section[data-testid="stSidebar"] h4,
  section[data-testid="stSidebar"] p,
  section[data-testid="stSidebar"] span,
  section[data-testid="stSidebar"] div,
  section[data-testid="stSidebar"] label {{
    color: #111111 !important;
  }}

  /* Etiquetas de los widgets (multiselect, slider) */
  section[data-testid="stSidebar"] .stMultiSelect label,
  section[data-testid="stSidebar"] .stSlider label,
  section[data-testid="stSidebar"] .stSelectbox label {{
    color: #111111 !important;
    font-weight: 600 !important;
  }}

  /* Valores del slider (número que aparece) */
  section[data-testid="stSidebar"] .stSlider p,
  section[data-testid="stSidebar"] .stSlider span {{
    color: #111111 !important;
  }}

  /* Texto dentro de los chips del multiselect */
  section[data-testid="stSidebar"] .stMultiSelect span {{
    color: #111111 !important;
  }}

  /* Separador --- */
  section[data-testid="stSidebar"] hr {{
    border-color: #1B4F72;
    opacity: 0.3;
  }}
</style>
""",
    unsafe_allow_html=True,
)

# ─────────────────────────────────────────────
# CARGA DE DATOS (cacheada)
# ─────────────────────────────────────────────
BASE = os.path.dirname(os.path.abspath(__file__))


@st.cache_data(show_spinner="Cargando datos...")
def cargar_datos():
    df = pd.read_parquet(os.path.join(BASE, "outputs/data_clean.parquet"))
    rfm = pd.read_parquet(os.path.join(BASE, "outputs/rfm_con_precio.parquet"))
    return df, rfm


df_global, rfm_global = cargar_datos()

_labels_edad = [
    "Niño (0-12)",
    "Adolescente (13-18)",
    "Joven (19-25)",
    "Adulto Joven (26-35)",
    "Adulto (36-50)",
    "Adulto Mayor (51-65)",
    "Senior (65+)",
]

# ─────────────────────────────────────────────
# SIDEBAR — FILTROS
# ─────────────────────────────────────────────
st.sidebar.markdown("## 🎛️ Filtros")

años_disp = sorted(df_global["year"].dropna().unique().astype(int).tolist())
años_sel = st.sidebar.multiselect("Año", años_disp, default=años_disp)

sedes_disp = sorted(df_global["sede"].dropna().unique().tolist())
sedes_sel = st.sidebar.multiselect("Sede / Parque", sedes_disp, default=sedes_disp)

generos_disp = sorted(df_global["genero"].dropna().unique().tolist())
genero_sel = st.sidebar.multiselect("Género", generos_disp, default=generos_disp)

st.sidebar.markdown("---")
st.sidebar.markdown("### ⚙️ Smart Pricing")
precio_base = st.sidebar.slider(
    "Precio Base (COP)", 3_000, 10_000, 4_700, 100, format="$%d"
)
dto_v1 = st.sidebar.slider("Dto. 1ª visita (%)", 0, 30, 10)
dto_v2 = st.sidebar.slider("Dto. 2ª visita (%)", 0, 30, 8)
dto_v3 = st.sidebar.slider("Dto. 3ª visita (%)", 0, 30, 15)
dto_vr = st.sidebar.slider("Dto. Recurrente (%)", 0, 30, 20)
dto_jov_extra = st.sidebar.slider("Dto. adicional Joven 19-25 (%)", 0, 10, 5)

# Dataset filtrado
df = df_global[
    df_global["year"].isin(años_sel)
    & df_global["sede"].isin(sedes_sel)
    & df_global["genero"].isin(genero_sel)
].copy()

# ─────────────────────────────────────────────
# MÉTRICAS GLOBALES
# ─────────────────────────────────────────────
u24 = set(df[df["year"] == 2024]["code_anon"])
u25 = set(df[df["year"] == 2025]["code_anon"])
retenidos = u24 & u25
freq_usr = df.groupby("code_anon")["fecha"].count()
recurrentes = (freq_usr >= 3).sum()
total_u = freq_usr.shape[0]
arpu = df.groupby("code_anon")["valor_neto"].sum().mean()
puente = (freq_usr == 2).sum()

# ─────────────────────────────────────────────
# HEADER
# ─────────────────────────────────────────────
st.title("🏞️ Smart Pricing — Seguimiento Estratégico de Parques")
st.caption("Metodología CRISP-DM · Analista de Datos – Mercadeo · 2024-2025")
st.markdown("---")

# ─────────────────────────────────────────────
# KPI CARDS
# ─────────────────────────────────────────────
c1, c2, c3, c4, c5 = st.columns(5)


def kpi_card(col, valor, label, meta, es_ok=None):
    color_sub = f"kpi-ok" if es_ok else "kpi-sub"
    col.markdown(
        f"""<div class="kpi-card">
        <p class="kpi-val">{valor}</p>
        <p class="kpi-lab">{label}</p>
        <p class="{color_sub}">{meta}</p>
    </div>""",
        unsafe_allow_html=True,
    )


ret_pct = len(retenidos) / len(u24) * 100 if u24 else 0
rec_pct = recurrentes / total_u * 100 if total_u else 0
freq_prom = freq_usr.mean() if total_u else 0

kpi_card(c1, f"{ret_pct:.1f}%", "Tasa de Retención", "Meta: 15%", ret_pct >= 15)
kpi_card(c2, f"{rec_pct:.1f}%", "Tasa Recurrencia (≥3v)", "Meta: 15%", rec_pct >= 15)
kpi_card(c3, f"{freq_prom:.2f}", "Visitas Prom./Usuario", "Meta: 2.0", freq_prom >= 2)
kpi_card(c4, f"${arpu:,.0f}", "ARPU (COP)", "Meta: +10%", False)
kpi_card(c5, f"{puente:,}", "Usuarios Puente (2v)", "Segmento accionable", False)

st.markdown("<br>", unsafe_allow_html=True)

# ─────────────────────────────────────────────
# TABS PRINCIPALES
# ─────────────────────────────────────────────
tab1, tab2, tab3, tab4 = st.tabs(
    [
        "📊 Tendencias de Asistencia",
        "👥 Segmentación RFM",
        "💰 Simulador Smart Pricing",
        "🎯 Estrategia & KPIs",
    ]
)

# ══════════════════════════════════════════════
# TAB 1 — TENDENCIAS
# ══════════════════════════════════════════════
with tab1:
    st.subheader("Comportamiento de Asistencia 2024-2025")

    col1, col2 = st.columns(2)

    # Visitas mensuales
    monthly = df.groupby(["year", "month"])["code_anon"].count().reset_index()
    monthly.columns = ["year", "month", "visitas"]
    monthly["year"] = monthly["year"].astype(int)
    meses_es = {
        1: "Ene",
        2: "Feb",
        3: "Mar",
        4: "Abr",
        5: "May",
        6: "Jun",
        7: "Jul",
        8: "Ago",
        9: "Sep",
        10: "Oct",
        11: "Nov",
        12: "Dic",
    }
    monthly["mes_label"] = monthly["month"].map(meses_es)

    fig_t = px.line(
        monthly,
        x="month",
        y="visitas",
        color="year",
        color_discrete_map={2024: C_AZUL, 2025: C_ROJO},
        markers=True,
        labels={"month": "Mes", "visitas": "Visitas", "year": "Año"},
        title="Tendencia Mensual de Visitas",
    )
    fig_t.update_xaxes(tickvals=list(range(1, 13)), ticktext=list(meses_es.values()))
    fig_t.update_layout(height=340, legend_title="Año")
    col1.plotly_chart(fig_t, use_container_width=True)

    # Flujo de usuarios
    fig_f = go.Figure()
    cats = ["Usuarios 2024", "Retenidos 2025", "Nuevos 2025", "Perdidos"]
    vals = [len(u24), len(retenidos), len(u25 - u24), len(u24 - u25)]
    cols = [C_AZUL, C_VERDE, "#2980B9", C_ROJO]
    fig_f.add_bar(
        x=cats,
        y=vals,
        marker_color=cols,
        text=[f"{v:,}" for v in vals],
        textposition="outside",
    )
    fig_f.update_layout(
        title="Flujo de Usuarios 2024 → 2025",
        yaxis_title="Usuarios",
        height=340,
        showlegend=False,
        yaxis_tickformat=",",
    )
    col2.plotly_chart(fig_f, use_container_width=True)

    # Visitas por sede y año
    sede_yr = df.groupby(["sede", "year"])["code_anon"].count().reset_index()
    sede_yr.columns = ["sede", "year", "visitas"]
    sede_yr["year"] = sede_yr["year"].astype(int)
    fig_s = px.bar(
        sede_yr,
        x="sede",
        y="visitas",
        color="year",
        barmode="group",
        color_discrete_map={2024: C_AZUL, 2025: C_ROJO},
        labels={"sede": "Parque", "visitas": "Visitas", "year": "Año"},
        title="Visitas por Sede y Año",
    )
    fig_s.update_xaxes(tickangle=45)
    fig_s.update_layout(height=400, yaxis_tickformat=",")
    st.plotly_chart(fig_s, use_container_width=True)

    # Distribución por género y segmento etario
    col3, col4 = st.columns(2)
    gen_cnt = df["genero"].value_counts().reset_index()
    gen_cnt.columns = ["genero", "n"]
    fig_g = px.pie(
        gen_cnt,
        names="genero",
        values="n",
        color_discrete_sequence=[C_AZUL, C_ROJO],
        title="Distribución por Género",
    )
    col3.plotly_chart(fig_g, use_container_width=True)

    seg_cnt = df["segmento_edad"].value_counts().reindex(_labels_edad).reset_index()
    seg_cnt.columns = ["segmento", "n"]
    fig_se = px.bar(
        seg_cnt,
        x="segmento",
        y="n",
        color_discrete_sequence=[C_AZUL],
        title="Visitas por Segmento Etario",
        labels={"segmento": "Segmento", "n": "Visitas"},
    )
    fig_se.update_xaxes(tickangle=30)
    fig_se.update_layout(height=340, yaxis_tickformat=",")
    col4.plotly_chart(fig_se, use_container_width=True)

# ══════════════════════════════════════════════
# TAB 2 — SEGMENTACIÓN RFM
# ══════════════════════════════════════════════
with tab2:
    st.subheader("Segmentación RFM y Clusters K-Means")

    col1, col2 = st.columns(2)

    # Distribución RFM
    rfm_cnt = rfm_global["rfm_label"].value_counts().reset_index()
    rfm_cnt.columns = ["segmento", "usuarios"]
    pal_rfm = [C_VERDE, C_AZUL, C_ROJO, C_NARANJA, C_MORADO, "#117A65", C_GRIS]
    fig_rfm = px.pie(
        rfm_cnt,
        names="segmento",
        values="usuarios",
        color_discrete_sequence=pal_rfm,
        title="Distribución de Segmentos RFM",
    )
    fig_rfm.update_traces(
        textposition="inside", textinfo="percent+label", textfont_size=9
    )
    col1.plotly_chart(fig_rfm, use_container_width=True)

    # Scatter RFM recencia vs frecuencia
    rfm_samp = rfm_global.sample(min(5000, len(rfm_global)), random_state=42)
    fig_sc = px.scatter(
        rfm_samp,
        x="recencia",
        y="frecuencia",
        color="rfm_label",
        size="valor_medio",
        hover_data=["valor_medio", "segmento_edad"],
        color_discrete_sequence=pal_rfm,
        labels={
            "recencia": "Días desde última visita",
            "frecuencia": "Nº Visitas",
            "rfm_label": "Segmento",
        },
        title="RFM: Recencia vs Frecuencia (tamaño = valor)",
    )
    fig_sc.update_layout(height=380)
    col2.plotly_chart(fig_sc, use_container_width=True)

    # Tabla resumen por segmento
    rfm_sum = (
        rfm_global.groupby("rfm_label")
        .agg(
            Usuarios=("code_anon", "count"),
            Recencia_Prom=("recencia", "mean"),
            Frecuencia_Prom=("frecuencia", "mean"),
            Valor_Prom=("valor_medio", "mean"),
            Pct_Recurrentes=("es_recurrente", "mean"),
        )
        .round(1)
        .reset_index()
    )
    rfm_sum["Valor_Prom"] = rfm_sum["Valor_Prom"].apply(lambda x: f"${x:,.0f}")
    rfm_sum["Pct_Recurrentes"] = rfm_sum["Pct_Recurrentes"].apply(
        lambda x: f"{x*100:.1f}%"
    )
    rfm_sum = rfm_sum.sort_values("Usuarios", ascending=False)
    st.dataframe(rfm_sum, use_container_width=True, hide_index=True)

    # Retención por segmento etario
    st.markdown("#### Retención Interanual por Segmento Etario")
    seg_ret_data = []
    for seg in _labels_edad:
        sub = df_global[df_global["segmento_edad"] == seg]
        s24 = set(sub[sub["year"] == 2024]["code_anon"])
        s25 = set(sub[sub["year"] == 2025]["code_anon"])
        if s24:
            seg_ret_data.append(
                {
                    "Segmento": seg,
                    "Retención (%)": round(len(s24 & s25) / len(s24) * 100, 1),
                    "Usuarios 2024": len(s24),
                }
            )
    sr_df = pd.DataFrame(seg_ret_data)
    fig_ret = px.bar(
        sr_df,
        x="Retención (%)",
        y="Segmento",
        orientation="h",
        color="Retención (%)",
        color_continuous_scale=["#E74C3C", "#F9E79F", "#1E8449"],
        text="Retención (%)",
        labels={"Segmento": "", "Retención (%)": "% Retención"},
        title="% Retención 2024→2025 por Segmento Etario",
    )
    fig_ret.update_traces(texttemplate="%{text:.1f}%", textposition="outside")
    fig_ret.update_layout(height=380, coloraxis_showscale=False)
    st.plotly_chart(fig_ret, use_container_width=True)

# ══════════════════════════════════════════════
# TAB 3 — SMART PRICING
# ══════════════════════════════════════════════
with tab3:
    st.subheader("Modelo Analítico: Smart Pricing")

    # Insight 1
    col1, col2 = st.columns(2)
    freq_price = (
        rfm_global.groupby("frecuencia")
        .agg(precio_prom=("valor_medio", "mean"), n=("code_anon", "count"))
        .reset_index()
    )
    freq_price = freq_price[freq_price["frecuencia"].between(1, 15)]
    fig_ins1 = px.scatter(
        freq_price,
        x="frecuencia",
        y="precio_prom",
        size="n",
        trendline="ols",
        labels={"frecuencia": "Nº Visitas", "precio_prom": "Precio Prom. COP"},
        title="INSIGHT 2 · Elasticidad: Precio ↔ Frecuencia  (r = –0.89)",
        color_discrete_sequence=[C_AZUL],
    )
    fig_ins1.update_layout(yaxis_tickprefix="$", yaxis_tickformat=",", height=360)
    fig_ins1.add_vline(
        x=3, line_dash="dot", line_color=C_VERDE, annotation_text="Umbral 3v"
    )
    col1.plotly_chart(fig_ins1, use_container_width=True)

    # Insight 2 — Jóvenes
    seg_ins2 = (
        rfm_global.groupby("segmento_edad", observed=True)
        .agg(pct_rec=("es_recurrente", "mean"), avg_val=("valor_medio", "mean"))
        .reindex(_labels_edad)
        .reset_index()
    )
    seg_ins2["pct_rec"] *= 100
    fig_ins2 = make_subplots(specs=[[{"secondary_y": True}]])
    fig_ins2.add_bar(
        x=seg_ins2["segmento_edad"].astype(str),
        y=seg_ins2["pct_rec"],
        name="% Recurrentes",
        marker_color=C_AZUL,
        secondary_y=False,
    )
    fig_ins2.add_scatter(
        x=seg_ins2["segmento_edad"].astype(str),
        y=seg_ins2["avg_val"],
        name="Valor Prom.",
        mode="lines+markers",
        line=dict(color=C_NARANJA, width=2.5),
        secondary_y=True,
    )
    fig_ins2.update_xaxes(tickangle=30)
    fig_ins2.update_yaxes(title_text="% Recurrentes", secondary_y=False)
    fig_ins2.update_yaxes(
        title_text="Valor Prom. (COP)", tickprefix="$", tickformat=",", secondary_y=True
    )
    fig_ins2.update_layout(
        title="INSIGHT 1 · Joven 19-25: Mayor Valor, Menor Recurrencia",
        height=360,
        legend=dict(x=0.7, y=1),
    )
    col2.plotly_chart(fig_ins2, use_container_width=True)

    # Estructura de precios con sliders del sidebar
    st.markdown("#### Estructura de Precios Configurada")
    dtos_config = [dto_v1 / 100, dto_v2 / 100, dto_v3 / 100, dto_vr / 100]
    visitas_eje = [1, 2, 3, "4+"]
    precios_gen = [precio_base * (1 - d) for d in dtos_config]
    precios_jov = [
        min(precio_base * (1 - d - dto_jov_extra / 100), precio_base * 0.70)
        for d in dtos_config
    ]

    fig_sp = go.Figure()
    fig_sp.add_bar(
        x=[f"Visita #{v}" for v in visitas_eje],
        y=[precio_base] * 4,
        name="Precio Regular",
        marker_color=C_GRIS,
    )
    fig_sp.add_bar(
        x=[f"Visita #{v}" for v in visitas_eje],
        y=precios_gen,
        name="Smart Price General",
        marker_color=C_AZUL,
        text=[f"–{d}%" for d in [dto_v1, dto_v2, dto_v3, dto_vr]],
        textposition="outside",
    )
    fig_sp.add_bar(
        x=[f"Visita #{v}" for v in visitas_eje],
        y=precios_jov,
        name="Smart Price Joven 19-25",
        marker_color=C_NARANJA,
    )
    fig_sp.add_hline(
        y=precio_base,
        line_dash="dash",
        line_color=C_ROJO,
        annotation_text=f"Base: ${precio_base:,}",
    )
    fig_sp.update_layout(
        barmode="group",
        height=380,
        yaxis_tickprefix="$",
        yaxis_tickformat=",",
        title="Precios por Número de Visita (ajustable con sidebar)",
    )
    st.plotly_chart(fig_sp, use_container_width=True)

    # Simulador de impacto
    st.markdown("#### 📊 Simulador de Impacto Financiero")
    s1, s2, s3 = st.columns(3)
    n_puente_sim = int((freq_usr == 2).sum())
    conv_rate_s = s1.slider("Tasa conversión 2→3 visitas (%)", 5, 50, 20)
    n_riesgo_sim = int((rfm_global["rfm_label"] == "En Riesgo").shape[0])
    react_rate = s2.slider("Tasa reactivación 'En Riesgo' (%)", 2, 30, 10)
    meses_s = s3.slider("Horizonte de proyección (meses)", 3, 12, 6)

    conv_u = int(n_puente_sim * conv_rate_s / 100)
    react_u = int(n_riesgo_sim * react_rate / 100)
    ing_conv = conv_u * precio_base * (1 - dto_v3 / 100)
    ing_react = react_u * precio_base * (1 - dto_vr / 100)
    ing_total = ing_conv + ing_react

    m1, m2, m3, m4 = st.columns(4)
    m1.metric(
        "Usuarios Convertidos", f"{conv_u:,}", f"{conv_rate_s}% del segmento puente"
    )
    m2.metric("Usuarios Reactivados", f"{react_u:,}", f"{react_rate}% de 'En Riesgo'")
    m3.metric("Ingreso Conversión", f"${ing_conv/1e6:.1f}M COP", "")
    m4.metric(
        "Ingreso Total Estimado", f"${ing_total/1e6:.1f}M COP", f"en {meses_s} meses"
    )

# ══════════════════════════════════════════════
# TAB 4 — ESTRATEGIA & KPIs
# ══════════════════════════════════════════════
with tab4:
    st.subheader("Estrategia por Segmento + Framework de KPIs")

    estrategia_df = pd.DataFrame(
        [
            {
                "P": 1,
                "Segmento": "Potencial Recurrente",
                "Usuarios": 11_476,
                "Acción": "Campaña 3ª visita –15% por QR + email",
                "Canal": "Email + Push + QR taquilla",
                "Ventana": "60 días",
                "Meta": "Conv. 2→3: 20%",
            },
            {
                "P": 2,
                "Segmento": "En Riesgo",
                "Usuarios": 32_073,
                "Acción": "Reactivación 'Te extrañamos' –20%",
                "Canal": "Email + Retargeting + WhatsApp",
                "Ventana": "45 días",
                "Meta": "Reactivación: 10%",
            },
            {
                "P": 3,
                "Segmento": "Joven 19-25",
                "Usuarios": 6_785,
                "Acción": "Plan Joven Activo: 3x2 + nocturno",
                "Canal": "Instagram/TikTok + Universidades",
                "Ventana": "Trimestral",
                "Meta": "Recurrencia joven: 10%",
            },
            {
                "P": 4,
                "Segmento": "Nuevo Prometedor",
                "Usuarios": 3_026,
                "Acción": "Onboarding serie email + cupón –10%",
                "Canal": "Email D+1/D+7/D+14 + WhatsApp",
                "Ventana": "30 días",
                "Meta": "2ª visita en 30d: 15%",
            },
        ]
    )
    st.dataframe(estrategia_df, use_container_width=True, hide_index=True)

    # Gráfico de tamaño de segmentos
    fig_seg = px.bar(
        estrategia_df.sort_values("Usuarios"),
        x="Usuarios",
        y="Segmento",
        orientation="h",
        color="Segmento",
        color_discrete_sequence=[C_MORADO, C_NARANJA, C_ROJO, C_VERDE],
        text="Usuarios",
        title="Volumen de Usuarios por Segmento Priorizado",
    )
    fig_seg.update_traces(texttemplate="%{text:,}", textposition="outside")
    fig_seg.update_layout(showlegend=False, height=280, xaxis_tickformat=",")
    st.plotly_chart(fig_seg, use_container_width=True)

    # KPI Framework
    st.markdown("#### 📌 Framework de KPIs")
    kpi_df = pd.DataFrame(
        [
            {
                "Categoría": "Retención",
                "KPI": "Tasa de Retención Interanual",
                "Baseline": "9.1%",
                "Meta": "15%",
                "Frecuencia": "Mensual",
            },
            {
                "Categoría": "Retención",
                "KPI": "Tasa de Recurrencia (≥3 visitas)",
                "Baseline": "7.1%",
                "Meta": "15%",
                "Frecuencia": "Mensual",
            },
            {
                "Categoría": "Frecuencia",
                "KPI": "Visitas Prom./Usuario/Año",
                "Baseline": "1.4",
                "Meta": "2.0",
                "Frecuencia": "Mensual",
            },
            {
                "Categoría": "Frecuencia",
                "KPI": "Conversión 2→3 Visitas",
                "Baseline": "N/A",
                "Meta": "20%",
                "Frecuencia": "Semanal",
            },
            {
                "Categoría": "Valor",
                "KPI": "ARPU",
                "Baseline": "$5,342",
                "Meta": "+10%",
                "Frecuencia": "Mensual",
            },
            {
                "Categoría": "Valor",
                "KPI": "LTV por Segmento",
                "Baseline": "N/A",
                "Meta": "+20%",
                "Frecuencia": "Trimestral",
            },
            {
                "Categoría": "Adquisición",
                "KPI": "Nuevos Usuarios / Mes",
                "Baseline": "~6,808",
                "Meta": "+15%",
                "Frecuencia": "Mensual",
            },
            {
                "Categoría": "Adquisición",
                "KPI": "CAC por Segmento y Canal",
                "Baseline": "N/A",
                "Meta": "<$15K",
                "Frecuencia": "Por campaña",
            },
            {
                "Categoría": "Reactivación",
                "KPI": "Tasa de Reactivación",
                "Baseline": "N/A",
                "Meta": "10%",
                "Frecuencia": "Por campaña",
            },
            {
                "Categoría": "Satisfacción",
                "KPI": "NPS por Parque",
                "Baseline": "N/A",
                "Meta": ">50",
                "Frecuencia": "Trimestral",
            },
        ]
    )
    st.dataframe(kpi_df, use_container_width=True, hide_index=True)

    # Explicación de relevancia
    with st.expander("📖 ¿Por qué son relevantes estos KPIs?"):
        st.markdown("""
        | KPI | Relevancia estratégica |
        |-----|------------------------|
        | **Tasa de Retención** | Diagnóstico central: el 90.9% de los usuarios se pierde cada año. Es la principal alarma del negocio. |
        | **Tasa de Recurrencia** | Valida directamente si el smart pricing está logrando el objetivo de 3+ visitas. |
        | **Conversión 2→3 visitas** | KPI táctico del segmento puente (56,899 usuarios). Es el indicador más sensible a las campañas. |
        | **ARPU** | Controla que los descuentos no erosionen el ingreso por usuario. Si cae, el modelo necesita ajuste. |
        | **CAC** | Permite comparar eficiencia entre canales (email vs social ads vs QR) y reasignar presupuesto. |
        | **Tasa de Reactivación** | Mide el ROI de las campañas sobre los 32,073 usuarios 'En Riesgo'. |
        | **NPS** | La satisfacción precede a la recurrencia. Un NPS bajo predice churn futuro con 2-3 meses de anticipación. |
        """)

# Footer
st.markdown("---")
st.caption("🏞️ Parques · Tablero Smart Pricing · CRISP-DM · Analista de Mercadeo 2026")