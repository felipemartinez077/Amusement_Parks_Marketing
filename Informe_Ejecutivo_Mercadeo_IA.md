# Informe Ejecutivo: Estrategia de Mercadeo con IA – Parques 2024-2025

## 1. Segmentación y Oportunidad

El análisis de los comportamientos de asistencia durante 2024 y 2025 revela una oportunidad crítica de crecimiento basada en la retención. Actualmente, el negocio enfrenta una **tasa de abandono anual del 90.9%**, donde solo el 9.1% de los usuarios de 2024 regresaron en 2025. La estructura de la base de usuarios está altamente fragmentada, con un **51.9% de usuarios que asisten una sola vez**, lo que indica una barrera significativa para establecer hábitos de visita.

A través de un modelo de **Clustering K-Means** y análisis **RFM (Recencia, Frecuencia, Valor Monetario)**, se han priorizado los siguientes segmentos para la estrategia de atracción y retención:

| Segmento Priorizado | Volumen | Hallazgo Clave | Oportunidad |
|:---|:---|:---|:---|
| **Potencial Recurrente** | 11,476 | Usuarios con 2 visitas que están a un paso del umbral de recurrencia. | Alta probabilidad de conversión a usuario frecuente con incentivos tácticos. |
| **En Riesgo** | 32,073 | Usuarios históricos con alta frecuencia previa pero inactivos hace >6 meses. | Reactivación de una base que ya conoce y valoró el producto. |
| **Joven (19-25)** | 6,785 | Pagan el valor neto más alto ($7,363) pero tienen la menor retención (5.6%). | Segmento de alto valor desaprovechado por barreras de precio/oferta. |
| **Nuevo Prometedor** | 3,026 | Usuarios con su primera visita reciente y comportamiento positivo. | Establecer el hábito de visita desde el inicio mediante onboarding digital. |

> **Insight Principal:** El segmento de jóvenes (19-25 años) representa la mayor oportunidad de rentabilidad por visita, pero su baja fidelidad sugiere que el modelo actual de precio único no resuena con sus hábitos de consumo.

## 2. Modelo Analítico: Smart Pricing para la Recurrencia

Se diseñó un modelo de **Smart Pricing** orientado a incentivar que los usuarios alcancen el umbral de **mínimo 3 visitas al año**. El modelo se sustenta en dos insights derivados de los datos:

1.  **Elasticidad Precio-Frecuencia (r = -0.89):** Existe una correlación negativa fuerte donde el precio promedio pagado disminuye orgánicamente a medida que aumenta la frecuencia. El modelo formaliza esta tendencia para acelerar la decisión de visita.
2.  **Barrera del Segmento Puente:** Identificamos 56,899 usuarios con exactamente 2 visitas. El modelo aplica el descuento más agresivo precisamente en la **3ª visita** para romper la inercia y consolidar la recurrencia.

### Estructura del Modelo Propuesto

El modelo aplica descuentos progresivos basados en el número de visita del usuario en el año calendario:

*   **Visita 1:** 10% de descuento (Incentivo de entrada/atracción).
*   **Visita 2:** 8% de descuento (Mantenimiento del momentum).
*   **Visita 3:** **15% de descuento** (Incentivo crítico de recurrencia).
*   **Visita 4+:** 20% de descuento (Fidelización y recompensa).
*   **Bono Joven:** +5% de descuento adicional para el segmento 19-25 años (Tope máximo 30%).

Este modelo contribuye a la **atracción** al reducir el riesgo percibido del primer pago y al **incremento de frecuencia** al convertir el ahorro en un beneficio tangible por lealtad, transformando una transacción esporádica en una relación recurrente.

## 3. Estrategia sobre el Mercado Potencial

Para capitalizar los segmentos priorizados, se ejecutarán las siguientes acciones tácticas:

| Segmento | Acción Táctica | Canal de Comunicación | Meta (KPI) |
|:---|:---|:---|:---|
| **Potencial Recurrente** | Campaña "Tu 3ª visita con -15%". | QR en taquilla + Email + Push App. | 20% Conv. 2→3 visitas. |
| **En Riesgo** | Campaña "Te extrañamos" con -20% reactivación. | WhatsApp + Retargeting Meta Ads. | 10% Tasa Reactivación. |
| **Joven (19-25)** | Plan "Joven Activo": 3x2 + Acceso Nocturno. | Instagram / TikTok Ads + Influencers. | 10% Recurrencia Joven. |
| **Nuevo Prometedor** | Onboarding digital: Serie de 3 correos bienvenida. | Email automatizado + Cupón 2ª visita. | 15% Retención 30 días. |

## 4. Medición y Seguimiento (Tablero de Control)

Se ha desarrollado un tablero interactivo en **Streamlit** que permite monitorear la salud del negocio y la efectividad de la estrategia en tiempo real. Los indicadores clave (KPIs) definidos son:

1.  **Tasa de Retención Interanual (Meta: 15%):** Mide la sostenibilidad a largo plazo de la base de usuarios.
2.  **Tasa de Recurrencia ≥3 visitas (Meta: 15%):** Valida el éxito directo del modelo Smart Pricing.
3.  **Conversión Segmento Puente (Meta: 20%):** Mide la efectividad táctica de la campaña de 3ª visita.
4.  **ARPU (Ingreso Promedio por Usuario):** Asegura que los descuentos incrementen el volumen sin erosionar la rentabilidad total.

> **Conclusión:** La transición de un modelo de precio estático a uno dinámico basado en IA permitirá no solo detener la pérdida masiva de usuarios, sino construir una base recurrente que incremente el LTV (Life Time Value) del cliente en un horizonte de 12 meses.
