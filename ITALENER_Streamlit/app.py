import streamlit as st
import pandas as pd
import plotly.express as px
from analisis import maestro_actual, analizar, visible, excel, CANALES
from indicadores import cobertura_diaria, comparar_respaldos, resumen_respaldos, comparar_periodos, excel_individual

st.set_page_config(page_title='TIC ENERGY | ITALENER',page_icon='⚡',layout='wide')
st.markdown('''<style>
[data-testid="stMetric"] {border:1px solid #DCE5EF;border-radius:12px;padding:16px;background:rgba(75,117,160,.045)}
[data-testid="stSidebar"] {border-right:1px solid #DCE5EF}
.block-container {padding-top:2rem;max-width:1550px}
</style>''',unsafe_allow_html=True)
st.title('⚡ TIC ENERGY | ITALENER')
st.caption('CGM · ENERGY ANALYTICS / V2.1 · Control de medición y consumos')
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
        st.session_state.pop('resultado',None);st.session_state.pop('reporte',None);st.session_state.pop('individual',None);st.rerun()
    st.caption('FM = 1 aplicado al volcado. Los factores externos son informativos. No se transmiten datos a SIMEX.')
if submit:
    st.session_state.pop('resultado',None);st.session_state.pop('reporte',None);st.session_state.pop('individual',None)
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
nav=st.radio('Sección',['Dashboard','Inventario y faltantes','Consumos','Reactiva','Cobertura','Principal / Respaldo','Comparar períodos','Calidad','Exportar'],horizontal=True,label_visibility='collapsed')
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
    st.subheader('Evolución diaria de la cobertura')
    cd=cobertura_diaria(r)
    hist=cd.groupby(['Fecha','Estado']).size().reset_index(name='Medidores')
    st.plotly_chart(px.bar(hist,x='Fecha',y='Medidores',color='Estado',color_discrete_map={'COMPLETO':'#17966B','POR REVISAR':'#D9A21B','SIN DATOS':'#DC5353'}),use_container_width=True)
    st.subheader('Pendientes del último día');tabla(r['pendientes'])
elif nav=='Inventario y faltantes':
    filtro=st.multiselect('Estado en todo el período',['COMPLETO','POR REVISAR','SIN DATOS'],default=['COMPLETO','POR REVISAR','SIN DATOS'])
    buscar=st.text_input('Buscar frontera, SIC o serial')
    d=inv[inv.Estado.isin(filtro)]
    if buscar:d=d[d[['nombre_frontera','serial_medidor','SIC']].astype(str).apply(lambda s:s.str.contains(buscar,case=False,regex=False)).any(axis=1)]
    tabla(d)
    st.subheader('Faltantes por día y canal');tabla(diario[diario.Estado.eq('SIN DATOS')][['Fecha','Serial','Frontera','Rol','Canal','Estado']])
    st.subheader('Pendientes último día (canales faltantes o con calidad por revisar)');tabla(r['pendientes'])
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
    st.subheader('Perfil de carga horario')
    h=r['horario']
    canal_mapa=st.selectbox('Canal del mapa de calor',CANALES)
    hm=h[h['_SERIAL_KEY'].eq(med)&h.Canal.eq(canal_mapa)].copy()
    if not hm.empty:
        hm['Dia']=hm.FechaHora.dt.strftime('%Y-%m-%d')
        mat=hm.pivot(index='Dia',columns='Hora',values='Energia').reindex(columns=range(24))
        import plotly.graph_objects as go
        st.plotly_chart(go.Figure(go.Heatmap(z=mat.to_numpy(dtype=float),x=list(mat.columns),y=list(mat.index),colorscale='Viridis',hoverongaps=False,colorbar={'title':canal_mapa})).update_layout(xaxis_title='Hora',yaxis_title='Día'),use_container_width=True)
    if st.button('Preparar Excel de este medidor'):
        st.session_state['individual']=(med,excel_individual(r,med))
    individual=st.session_state.get('individual')
    if individual and individual[0]==med:
        st.download_button('Descargar Excel individual',individual[1],f'ITALENER_{med}.xlsx','application/vnd.openxmlformats-officedocument.spreadsheetml.sheet')
elif nav=='Reactiva':
    a=r['reactiva'];st.caption('Excedente operativo = máximo(0, Q+ − umbral × A+). Solo pares no negativos disponibles. No es una liquidación de penalizaciones.')
    st.metric('Excedente registrado (todos los roles)',fmt(a.Excedente.sum()),help='kVArh. Incluye medidores de respaldo.')
    if not a.empty:
        rank=a.groupby(['Serial','Frontera','Rol'],as_index=False).agg(Excedente=('Excedente','sum'),Horas_alerta=('Hora','count')).sort_values('Excedente',ascending=False)
        st.plotly_chart(px.bar(rank.head(15).sort_values('Excedente'),x='Excedente',y='Frontera',color='Rol',orientation='h',title='15 mayores excedentes registrados'),use_container_width=True)
        tabla(rank)
    tabla(a)
elif nav=='Cobertura':
    st.subheader('Calendario de disponibilidad')
    cd=cobertura_diaria(r)
    rol=st.selectbox('Rol',['Todos','Principal','Respaldo'],key='cobertura_rol')
    if rol!='Todos': cd=cd[cd.TIPO.str.casefold().eq(rol.casefold())]
    cd['Medidor']=cd.nombre_frontera+' | '+cd.serial_medidor
    cd['Dia']=cd.Fecha.dt.strftime('%Y-%m-%d')
    cd['Nivel']=cd.Estado.map({'SIN DATOS':0,'POR REVISAR':1,'COMPLETO':2})
    mat=cd.pivot(index='Medidor',columns='Dia',values='Nivel')
    if not mat.empty:
        import plotly.graph_objects as go
        fig=go.Figure(go.Heatmap(z=mat.to_numpy(dtype=float),x=list(mat.columns),y=list(mat.index),zmin=0,zmax=2,colorscale=[[0,'#DC5353'],[.2499,'#DC5353'],[.25,'#D9A21B'],[.7499,'#D9A21B'],[.75,'#17966B'],[1,'#17966B']],colorbar={'tickvals':[0,1,2],'ticktext':['Sin datos','Por revisar','Completo']}))
        fig.update_layout(height=max(380,min(2200,25*len(mat)+120)),xaxis_title='Fecha')
        st.plotly_chart(fig,use_container_width=True)
    tabla(cd[cd.Estado.ne('COMPLETO')].drop(columns=['Nivel','Dia','Medidor']))
elif nav=='Principal / Respaldo':
    st.subheader('Conciliación diaria de medidores')
    st.caption('Emparejamiento por SIC oficial único. Solo se calculan diferencias entre registros completos. Diferencia = respaldo − principal.')
    pares=comparar_respaldos(r)
    umbral=st.slider('Tolerancia operativa (%)',0,30,5)
    canal=st.selectbox('Canal',CANALES,key='canal_resp')
    res=resumen_respaldos(pares,umbral)
    st.metric('Fronteras emparejadas',pares.SIC.nunique())
    tabla(res[res.Canal.eq(canal)])
    if not pares.empty:
        sic=st.selectbox('Frontera',sorted(pares.SIC.unique()))
        det=pares[pares.SIC.eq(sic)&pares.Canal.eq(canal)]
        g=det[det.Comparable]
        if not g.empty:
            st.plotly_chart(px.line(g,x='Fecha',y=['Energia_Principal','Energia_Respaldo'],markers=True,labels={'value':'Energía','variable':'Medidor'}),use_container_width=True)
        tabla(det)
elif nav=='Comparar períodos':
    st.subheader('Variaciones de consumo')
    st.caption('Ventanas de igual duración, sin solapamiento. Solo se calcula variación cuando todos los días de ambas ventanas están completos.')
    if len(dias)<2:
        st.info('Se necesitan al menos dos días.')
    else:
        lo,hi=dias[0].date(),dias[-1].date()
        a,b=st.columns(2)
        with a:
            ini_a=st.date_input('Inicio A',lo,min_value=lo,max_value=hi)
            fin_a=st.date_input('Fin A',lo,min_value=lo,max_value=hi)
        with b:
            ini_b=st.date_input('Inicio B',hi,min_value=lo,max_value=hi)
            fin_b=st.date_input('Fin B',hi,min_value=lo,max_value=hi)
        try:
            comp=comparar_periodos(r,ini_a,fin_a,ini_b,fin_b)
            canal=st.selectbox('Canal a comparar',CANALES)
            det=comp[comp.Canal.eq(canal)]
            st.metric('Medidores comparables',int(det.Comparable.sum()))
            tabla(det)
        except ValueError as exc:
            st.warning(str(exc))
elif nav=='Calidad':
    st.subheader('Control horario');tabla(r['novedades'])
    st.caption('AGPE nocturna usa kWhD como criterio operativo; validar el sentido de energía de cada frontera antes de concluir que existe generación.')
    st.subheader('Canales y períodos por revisar');tabla(diario[~diario.Estado.eq('COMPLETO')])
    st.subheader('Control de filas de origen');tabla(r['control'])
    st.subheader('Seriales excluidos por no pertenecer al maestro');tabla(r['fuera'])
else:
    st.subheader('Reporte integral Excel')
    st.caption('Formato corporativo TIC ENERGY · CGM: indicadores, matriz horizontal de 24 horas, resúmenes de consumos, alertas de reactiva, pendientes y comparaciones. Los datos faltantes se distinguen de los ceros reales.')
    if st.button('Preparar Excel',type='primary'):
        try:
            with st.spinner('Construyendo el reporte…'):st.session_state['reporte']=excel(r)
        except Exception as e:st.error(f'No se pudo exportar: {e}')
    if 'reporte' in st.session_state:st.download_button('Descargar Excel',st.session_state['reporte'],f'TIC_ENERGY_ITALENER_{dias[0]:%Y%m%d}_{dias[-1]:%Y%m%d}.xlsx','application/vnd.openxmlformats-officedocument.spreadsheetml.sheet')
