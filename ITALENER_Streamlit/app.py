import streamlit as st
import pandas as pd
import plotly.express as px
from analisis import maestro_actual, analizar, visible, excel, CANALES

st.set_page_config(page_title='TIC ENERGY | ITALENER',page_icon='⚡',layout='wide')
st.markdown('''<style>
[data-testid="stMetric"] {border:1px solid #DCE5EF;border-radius:12px;padding:16px;background:rgba(75,117,160,.045)}
[data-testid="stSidebar"] {border-right:1px solid #DCE5EF}
.block-container {padding-top:2rem;max-width:1550px}
</style>''',unsafe_allow_html=True)
st.title('⚡ TIC ENERGY | ITALENER')
st.caption('CGM · ENERGY ANALYTICS / V1.0 · Control de medición y consumos')
with st.sidebar:
    st.header('Centro de control')
    maestro_file=st.file_uploader('Actualizar maestro (opcional)',type=['xlsx','csv'],help='Consolidado MEDIDORES SIMEX o maestro normalizado. Se usa durante esta sesión.')
    try:
        maestro=maestro_actual(maestro_file.getvalue(),maestro_file.name) if maestro_file else maestro_actual()
    except Exception as e:
        st.error(f'Maestro inválido: {e}');st.stop()
    st.success(f'{len(maestro)} medidores activos · '+('maestro cargado' if maestro_file else 'corte 03/12/2026'))
    with st.form('analisis'):
        volcado=st.file_uploader('Volcado SIMEX',type=['csv','xlsx'])
        reactiva=st.slider('Umbral reactiva / activa (%)',0,100,50,5)
        pico=st.slider('Máximo horario / diario (%)',10,100,50,5)
        solar=st.checkbox('Alerta AGPE nocturna (kWhD)',True)
        submit=st.form_submit_button('Analizar consumos',type='primary',use_container_width=True)
    if st.button('Limpiar sesión',use_container_width=True):
        st.session_state.pop('resultado',None);st.session_state.pop('reporte',None);st.rerun()
    st.caption('FM = 1 aplicado al volcado. Los factores externos son informativos. No se transmiten datos a SIMEX.')
if submit:
    st.session_state.pop('resultado',None);st.session_state.pop('reporte',None)
    if volcado is None:st.error('Carga el volcado SIMEX antes de analizar.')
    else:
        try:
            with st.spinner('Validando el inventario y los registros horarios…'):
                r=analizar(volcado.getvalue(),volcado.name,maestro,reactiva,pico,solar)
            st.session_state['resultado']=r
            st.session_state['archivo']=volcado.name
        except Exception as e:st.error(f'No se pudo procesar: {e}')
if 'resultado' not in st.session_state:
    st.info('Carga un volcado CSV o XLSX en el menú lateral y selecciona Analizar consumos. El inventario inicial ya está incorporado.')
    st.subheader('Inventario disponible');st.dataframe(visible(maestro),hide_index=True,use_container_width=True)
    st.stop()
r=st.session_state['resultado']; inv=r['inventario']; diario=r['diario']; dias=r['dias']
st.caption(f"Archivo analizado: {st.session_state['archivo']} | {dias[0]:%d/%m/%Y} – {dias[-1]:%d/%m/%Y} | {len(dias)} días")
st.caption('La vista usa el maestro y los parámetros del último análisis. Vuelve a pulsar Analizar si los cambias.')
k=st.columns(5)
for col,(label,val) in zip(k,[('Inventario activo',len(inv)),('Con datos',int(inv.Registros.gt(0).sum())),('Completos',int(inv.Estado.eq('COMPLETO').sum())),('Por revisar',int(inv.Estado.eq('POR REVISAR').sum())),('Sin datos',int(inv.Estado.eq('SIN DATOS').sum()))]):col.metric(label,val)
nav=st.radio('Sección',['Dashboard','Inventario y faltantes','Consumos','Reactiva','Calidad','Exportar'],horizontal=True,label_visibility='collapsed')
def tabla(d):st.dataframe(visible(d),hide_index=True,use_container_width=True)
def fmt(x):return 'Sin datos' if pd.isna(x) else f'{x:,.3f}'.replace(',','@').replace('.',',').replace('@','.')
if nav=='Dashboard':
    a,b=st.columns([1,2]);
    with a:
        dist=inv.Estado.value_counts().rename_axis('Estado').reset_index(name='Medidores')
        st.plotly_chart(px.pie(dist,names='Estado',values='Medidores',hole=.62,color='Estado',color_discrete_map={'COMPLETO':'#17966B','POR REVISAR':'#D9A21B','SIN DATOS':'#DC5353'},title='Cobertura del período'),use_container_width=True)
    with b:
        roles=st.selectbox('Rol en la gráfica',['Principal','Respaldo','Todos (incluye respaldos)'])
        d=diario if roles.startswith('Todos') else diario[diario.Rol.str.casefold().eq(roles.casefold())]
        st.caption('Sumas por medidor; no constituyen un balance comercial neto. Los días sin datos no se imputan.')
        q=d.groupby('Canal').Energia.sum(min_count=1)
        cols=st.columns(4)
        for col,canal in zip(cols,CANALES):col.metric(canal,fmt(q.get(canal)),help='kWh para activa; kVArh para reactiva')
        g=d.groupby(['Fecha','Canal']).Energia.sum(min_count=1).reset_index()
        canal=st.selectbox('Canal de la gráfica',CANALES)
        st.plotly_chart(px.bar(g[g.Canal.eq(canal)],x='Fecha',y='Energia',title=f'Energía diaria registrada · {canal}'),use_container_width=True)
    st.subheader('Pendientes del último día');tabla(r['pendientes'])
elif nav=='Inventario y faltantes':
    filtro=st.multiselect('Estado en todo el período',['COMPLETO','POR REVISAR','SIN DATOS'],default=['COMPLETO','POR REVISAR','SIN DATOS'])
    buscar=st.text_input('Buscar frontera, SIC o serial')
    d=inv[inv.Estado.isin(filtro)]
    if buscar:d=d[d[['nombre_frontera','serial_medidor','SIC']].astype(str).apply(lambda s:s.str.contains(buscar,case=False,regex=False)).any(axis=1)]
    tabla(d)
    st.subheader('Faltantes por día y canal');tabla(diario[diario.Estado.eq('SIN DATOS')][['Fecha','Serial','Frontera','Rol','Canal','Estado']])
    st.subheader('Pendientes último día (menos de 4 canales disponibles)');tabla(r['pendientes'])
    txt='\n'.join(r['pendientes'].serial_medidor.astype(str))
    st.download_button('Descargar seriales pendientes (.txt)',txt,'pendientes_italener.txt','text/plain')
elif nav=='Consumos':
    labels=dict(zip(inv['_SERIAL_KEY'],inv['nombre_frontera']+' | '+inv['serial_medidor']+' | '+inv['TIPO']))
    med=st.selectbox('Medidor',list(labels),format_func=labels.get)
    canales=st.multiselect('Canales',CANALES,default=CANALES)
    frecuencia=st.radio('Resolución',['Horaria','Diaria','Mensual'],horizontal=True)
    key={'Horaria':'horario','Diaria':'diario','Mensual':'mensual'}[frecuencia]; x={'Horaria':'FechaHora','Diaria':'Fecha','Mensual':'Mes'}[frecuencia]
    d=r[key];d=d[d['_SERIAL_KEY'].eq(med)&d.Canal.isin(canales)].sort_values(x)
    if d.Energia.notna().any():
        # Separar escalas y unidades activa/reactiva.
        for familia,cc in [('Activa',['kWhD','kWhR']),('Reactiva',['kVarhD','kVarhR'])]:
            g=d[d.Canal.isin(cc)]
            if g.Energia.notna().any():st.plotly_chart(px.line(g,x=x,y='Energia',color='Canal',markers=frecuencia!='Horaria',title=f'Energía {familia.lower()}',labels={'Energia':'kWh' if familia=='Activa' else 'kVArh'}),use_container_width=True)
    else:st.warning('No existen datos para esta selección.')
    tabla(d)
elif nav=='Reactiva':
    a=r['reactiva'];st.caption('Excedente operativo = máximo(0, Q+ − umbral × A+). Solo pares no negativos disponibles. No es una liquidación de penalizaciones.')
    st.metric('Excedente registrado (todos los roles)',fmt(a.Excedente.sum()),help='kVArh. Incluye medidores de respaldo.')
    if not a.empty:
        rank=a.groupby(['Serial','Frontera','Rol'],as_index=False).agg(Excedente=('Excedente','sum'),Horas_alerta=('Hora','count')).sort_values('Excedente',ascending=False)
        st.plotly_chart(px.bar(rank.head(15).sort_values('Excedente'),x='Excedente',y='Frontera',color='Rol',orientation='h',title='15 mayores excedentes registrados'),use_container_width=True)
        tabla(rank)
    tabla(a)
elif nav=='Calidad':
    st.subheader('Control horario');tabla(r['novedades'])
    st.caption('AGPE nocturna usa kWhD como criterio operativo; validar el sentido de energía de cada frontera antes de concluir que existe generación.')
    st.subheader('Canales y períodos por revisar');tabla(diario[~diario.Estado.eq('COMPLETO')])
    st.subheader('Control de filas de origen');tabla(r['control'])
    st.subheader('Seriales excluidos por no pertenecer al maestro');tabla(r['fuera'])
else:
    st.subheader('Reporte integral Excel')
    st.caption('Incluye inventario, consumos horarios y diarios, mensual, faltantes, alertas y trazabilidad. Los datos faltantes se distinguen de los ceros reales.')
    if st.button('Preparar Excel',type='primary'):
        try:
            with st.spinner('Construyendo el reporte…'):st.session_state['reporte']=excel(r)
        except Exception as e:st.error(f'No se pudo exportar: {e}')
    if 'reporte' in st.session_state:st.download_button('Descargar Excel',st.session_state['reporte'],f'ITALENER_{dias[-1]:%Y%m%d}.xlsx','application/vnd.openxmlformats-officedocument.spreadsheetml.sheet')
