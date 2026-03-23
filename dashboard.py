import streamlit as st
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go

# ============================================================
# CONFIGURACIÓN INICIAL DE LA PÁGINA
# Esto SIEMPRE va primero, antes de cualquier otro comando de Streamlit
# ============================================================
st.set_page_config(
    page_title="Comparador de Videojuegos",
    page_icon="🎮",
    layout="wide"  # Usa todo el ancho de la pantalla
)

# ============================================================
# FUNCIÓN PARA CARGAR Y LIMPIAR LOS DATOS
# @st.cache_data hace que solo se lea el Excel UNA vez.
# Si el usuario mueve un filtro, NO vuelve a leer el archivo.
# ============================================================
@st.cache_data
def cargar_datos():
    archivo = "Ventas Videojuegos.xlsx"
    df = pd.read_excel(archivo)

    # --- Limpieza (Transform del ETL) ---
    df = df.dropna(subset=['Año'])       # Quitar filas sin año
    df['Año'] = df['Año'].astype(int)    # Año como número entero
    df['Nombre'] = df['Nombre'].astype(str)  # Nombres siempre como texto
    df['Plataforma'] = df['Plataforma'].astype(str)
    df['Genero'] = df['Genero'].astype(str)
    df['Editorial'] = df['Editorial'].astype(str)

    return df

# Intentamos cargar. Si el archivo no existe, mostramos error y paramos.
try:
    df = cargar_datos()
except Exception as e:
    st.error(f"No se pudo cargar el archivo: {e}")
    st.stop()

# ============================================================
# SIDEBAR - FILTROS
# Aquí el usuario escoge qué datos quiere ver.
# Cada widget devuelve el valor que el usuario seleccionó.
# ============================================================
st.sidebar.header("🔧 Filtros")

# Filtro de rango de años (slider con dos puntos)
año_min = int(df['Año'].min())
año_max = int(df['Año'].max())
rango_años = st.sidebar.slider(
    "Rango de años",
    min_value=año_min,
    max_value=año_max,
    value=(2000, 2016)  # Valores por defecto
)

# Filtro de plataformas (selección múltiple)
todas_plataformas = sorted(df['Plataforma'].unique().tolist())
plataformas = st.sidebar.multiselect(
    "Plataformas",
    options=todas_plataformas,
    default=['PS2', 'PS3', 'X360', 'Wii', 'DS', 'PS4']  # Las más populares
)

# Filtro de géneros
todos_generos = sorted(df['Genero'].unique().tolist())
generos = st.sidebar.multiselect(
    "Géneros",
    options=todos_generos,
    default=todos_generos  # Todos seleccionados por defecto
)

# ============================================================
# APLICAR FILTROS AL DATAFRAME
# Usamos las variables de arriba para filtrar los datos.
# El "&" significa "Y" (todas las condiciones deben cumplirse).
# ============================================================
df_filtrado = df[
    (df['Año'] >= rango_años[0]) &
    (df['Año'] <= rango_años[1]) &
    (df['Plataforma'].isin(plataformas)) &
    (df['Genero'].isin(generos))
]

# Si no hay datos con esos filtros, avisamos y paramos
if df_filtrado.empty:
    st.warning("⚠️ No hay datos con esos filtros. Intenta cambiar la selección.")
    st.stop()

# ============================================================
# TÍTULO PRINCIPAL
# ============================================================
st.title("🎮 Dashboard: Ventas Globales de Videojuegos")
st.caption(
    f"Mostrando **{len(df_filtrado):,}** juegos "
    f"entre **{rango_años[0]}** y **{rango_años[1]}** "
    f"en **{len(plataformas)}** plataformas"
)

# ============================================================
# KPIs - TARJETAS CON MÉTRICAS PRINCIPALES
# st.metric() crea esas tarjetas grandes con número y etiqueta.
# ============================================================
col1, col2, col3, col4 = st.columns(4)

ventas_totales = df_filtrado['Ventas Global'].sum()
juego_top = df_filtrado.loc[df_filtrado['Ventas Global'].idxmax(), 'Nombre']
editorial_top = df_filtrado.groupby('Editorial')['Ventas Global'].sum().idxmax()
total_juegos = len(df_filtrado)

col1.metric("💰 Ventas Totales", f"{ventas_totales:,.2f} M")
col2.metric("🏆 Juego #1", juego_top)
col3.metric("🏢 Editorial Líder", editorial_top)
col4.metric("🎯 Total Juegos", f"{total_juegos:,}")

st.markdown("---")

# ============================================================
# SECCIÓN 1: COMPARADOR DE PLATAFORMAS
# Esta es la parte original de tu proyecto.
# Compara las consolas seleccionadas en ventas y géneros.
# ============================================================
st.header("⚔️ Comparador de Plataformas")

# --- Gráfico: Ventas totales por plataforma (barras) ---
ventas_plataforma = (
    df_filtrado
    .groupby('Plataforma')['Ventas Global']
    .sum()
    .reset_index()
    .sort_values('Ventas Global', ascending=True)
)

fig_plataformas = px.bar(
    ventas_plataforma,
    x='Ventas Global',
    y='Plataforma',
    orientation='h',
    title="Ventas Globales por Plataforma (Millones)",
    color='Ventas Global',
    color_continuous_scale='Tealgrn'
)
fig_plataformas.update_layout(showlegend=False)
st.plotly_chart(fig_plataformas, use_container_width=True)

# --- Dos columnas: Ventas por Región y Géneros por Plataforma ---
col_izq, col_der = st.columns(2)

with col_izq:
    # Ventas por región para cada plataforma (barras agrupadas)
    regiones = df_filtrado.groupby('Plataforma')[
        ['Ventas NA', 'Ventas EU', 'Ventas JP', 'Ventas Otros']
    ].sum().reset_index()

    # "Melt" transforma las 4 columnas de región en filas
    # Esto es necesario para que Plotly pueda colorear por región
    regiones_melt = regiones.melt(
        id_vars='Plataforma',
        var_name='Región',
        value_name='Ventas'
    )
    # Renombrar para que se vea más bonito en la gráfica
    regiones_melt['Región'] = regiones_melt['Región'].replace({
        'Ventas NA': 'Norteamérica',
        'Ventas EU': 'Europa',
        'Ventas JP': 'Japón',
        'Ventas Otros': 'Otros'
    })

    fig_regiones = px.bar(
        regiones_melt,
        x='Plataforma',
        y='Ventas',
        color='Región',
        barmode='group',
        title="Ventas por Región y Plataforma"
    )
    st.plotly_chart(fig_regiones, use_container_width=True)

with col_der:
    # Género más popular en cada plataforma (heatmap)
    genero_plat = (
        df_filtrado
        .groupby(['Plataforma', 'Genero'])['Ventas Global']
        .sum()
        .reset_index()
    )
    # Pivot: filas = Género, columnas = Plataforma, valores = Ventas
    tabla_calor = genero_plat.pivot_table(
        index='Genero',
        columns='Plataforma',
        values='Ventas Global',
        fill_value=0
    )

    fig_heatmap = px.imshow(
        tabla_calor,
        title="Mapa de Calor: Género vs Plataforma",
        color_continuous_scale='YlOrRd',
        aspect='auto'
    )
    st.plotly_chart(fig_heatmap, use_container_width=True)

st.markdown("---")

# ============================================================
# SECCIÓN 2: RANKINGS DINÁMICOS
# Tops que cambian según los filtros del usuario.
# ============================================================
st.header("🏅 Rankings Dinámicos")

# El usuario escoge cuántos juegos ver en el ranking
cantidad_top = st.slider("¿Cuántos juegos mostrar en el ranking?", 5, 25, 10)

col_rank1, col_rank2 = st.columns(2)

with col_rank1:
    # Top N juegos más vendidos
    top_juegos = df_filtrado.nlargest(cantidad_top, 'Ventas Global')

    fig_top = px.bar(
        top_juegos,
        x='Ventas Global',
        y='Nombre',
        orientation='h',
        title=f"Top {cantidad_top} Juegos Más Vendidos",
        color='Plataforma'  # Colorear por plataforma para ver de qué consola son
    )
    fig_top.update_layout(yaxis={'categoryorder': 'total ascending'})
    st.plotly_chart(fig_top, use_container_width=True)

with col_rank2:
    # Top editoriales
    top_editoriales = (
        df_filtrado
        .groupby('Editorial')['Ventas Global']
        .sum()
        .nlargest(cantidad_top)
        .reset_index()
    )

    fig_editoriales = px.bar(
        top_editoriales,
        x='Ventas Global',
        y='Editorial',
        orientation='h',
        title=f"Top {cantidad_top} Editoriales",
        color='Ventas Global',
        color_continuous_scale='Purp'
    )
    fig_editoriales.update_layout(yaxis={'categoryorder': 'total ascending'})
    st.plotly_chart(fig_editoriales, use_container_width=True)

st.markdown("---")

# ============================================================
# SECCIÓN 3: EVOLUCIÓN TEMPORAL
# Cómo se comportaron las plataformas a lo largo del tiempo.
# ============================================================
st.header("📈 Evolución Temporal")

ventas_año_plat = (
    df_filtrado
    .groupby(['Año', 'Plataforma'])['Ventas Global']
    .sum()
    .reset_index()
)

fig_evolucion = px.line(
    ventas_año_plat,
    x='Año',
    y='Ventas Global',
    color='Plataforma',
    title="Evolución de Ventas por Plataforma",
    markers=True
)
st.plotly_chart(fig_evolucion, use_container_width=True)

st.markdown("---")

# ============================================================
# SECCIÓN 4: TABLA DE DATOS
# Para que el usuario pueda explorar los datos en detalle.
# ============================================================
st.header("📋 Datos Detallados")

# Checkbox para mostrar/ocultar la tabla (no ocupa espacio si no la necesitan)
if st.checkbox("Mostrar tabla de datos"):
    st.dataframe(
        df_filtrado.sort_values('Ventas Global', ascending=False),
        use_container_width=True
    )
