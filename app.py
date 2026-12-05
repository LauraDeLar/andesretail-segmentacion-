"""Fase 3 – Tablero ejecutivo AndesRetail (Streamlit)."""
import pickle
import pandas as pd
import plotly.express as px
import streamlit as st

st.set_page_config(page_title='AndesRetail – Tablero', layout='wide')


@st.cache_data
def cargar():
    df = pd.read_csv('andes_retail_clientes_segmentados.csv')
    with open('perfiles.pkl', 'rb') as f:
        perfiles = pickle.load(f)
    return df, perfiles


df, perfiles = cargar()
ORDEN = [perfiles[i]['nombre'] for i in sorted(perfiles)]

# ------------------------------------------------------------------
# Panel lateral: filtros globales
# ------------------------------------------------------------------
sb = st.sidebar
sb.header('Filtros globales')
seg = sb.multiselect('Segmento / Clúster', ORDEN, default=ORDEN)
paises = sorted(df['Pais'].unique())
pais = sb.multiselect('País', paises, default=paises)
cats = sorted(df['Categoria_Favorita'].unique())
cat = sb.multiselect('Categoría favorita', cats, default=cats)
canales = sorted(df['Canal_Principal'].unique())
canal = sb.multiselect('Canal principal', canales, default=canales)

g_min, g_max = float(df['Gasto_Total_USD'].min()), float(df['Gasto_Total_USD'].max())
gasto = sb.slider('Gasto total (USD)', g_min, g_max, (g_min, g_max))
r_min, r_max = int(df['Recencia_Dias'].min()), int(df['Recencia_Dias'].max())
rec = sb.slider('Recencia (días)', r_min, r_max, (r_min, r_max))

f = df[df['Segmento'].isin(seg) & df['Pais'].isin(pais) & df['Categoria_Favorita'].isin(cat)
       & df['Canal_Principal'].isin(canal)
       & df['Gasto_Total_USD'].between(gasto[0], gasto[1])
       & df['Recencia_Dias'].between(rec[0], rec[1])]

sb.download_button('⬇️ Descargar CSV filtrado', f.to_csv(index=False).encode('utf-8-sig'),
                   file_name='clientes_filtrados.csv', mime='text/csv')

# ------------------------------------------------------------------
# Cuerpo
# ------------------------------------------------------------------
st.title('AndesRetail – Segmentación de clientes')
tab1, tab2 = st.tabs(['📊 Resumen ejecutivo y KPIs', '📋 Detalle de clientes'])

with tab1:
    if f.empty:
        st.warning('No hay clientes con los filtros seleccionados.')
        st.stop()

    k1, k2, k3, k4 = st.columns(4)
    k1.metric('Clientes seleccionados', f'{len(f):,}')
    k2.metric('Gasto promedio (USD)', f"{f['Gasto_Total_USD'].mean():,.0f}")
    k3.metric('Recencia media (días)', f"{f['Recencia_Dias'].mean():.0f}")
    k4.metric('Satisfacción promedio', f"{f['Puntaje_Satisfaccion'].mean():.2f} / 5")

    st.subheader('Comparativo por clúster')
    t = (f.groupby('Cluster')
          .agg(Clientes=('Segmento', 'size'),
               Gasto_Prom_USD=('Gasto_Total_USD', 'mean'),
               Recencia_Prom=('Recencia_Dias', 'mean'),
               Frecuencia_Prom=('Frecuencia_Compras', 'mean'),
               Satisfaccion=('Puntaje_Satisfaccion', 'mean'))
          .round(1).reset_index())
    t.insert(1, 'Segmento', t['Cluster'].map(lambda c: perfiles[c]['nombre']))
    t['Descripción del perfil'] = t['Cluster'].map(lambda c: perfiles[c]['descripcion'])
    t['Oferta comercial'] = t['Cluster'].map(lambda c: perfiles[c]['oferta'])
    st.dataframe(t.drop(columns='Cluster'), hide_index=True, use_container_width=True)

    st.subheader('Composición de los segmentos')
    dim = st.radio('Ver por', ['Pais', 'Categoria_Favorita', 'Canal_Principal'], horizontal=True)
    comp = f.groupby([dim, 'Segmento']).size().reset_index(name='Clientes')
    fig = px.bar(comp, x=dim, y='Clientes', color='Segmento', barmode='stack',
                 category_orders={'Segmento': ORDEN})
    st.plotly_chart(fig, use_container_width=True)

with tab2:
    st.dataframe(f, hide_index=True, use_container_width=True)
