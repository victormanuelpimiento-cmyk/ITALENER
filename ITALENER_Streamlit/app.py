import streamlit as st
import pandas as pd
import plotly.express as px
from hashlib import sha256
from identidad import aplicar_identidad, logo_sidebar, cabecera, grafica, ESTADOS, PALETA
from analisis import maestro_actual, analizar, visible, excel, CANALES
from indicadores import cobertura_diaria, comparar_respaldos, resumen_respaldos, comparar_periodos, excel_individual

st.set_page_config(page_title='TIC ENERGY | ITALENER',page_icon='⚡',layout='wide')
aplicar_identidad()
px.defaults.color_discrete_sequence=PALETA
cabecera()

SECCIONES=['Dashboard','Inventario y faltantes','Consumos','Reactiva','Cobertura','Principal / Respaldo','Comparar períodos','Calidad','Exportar']
rev=st.session_state.get('upload_rev',0)
with st.sidebar:
    logo_sidebar()
    st.caption('PLATAFORMA DE MEDICIÓN · ITALENER')
    nav=st.radio('Navegación',SECCIONES,key='nav',label_visibility='collapsed',
                 format_func=lambda x: {'Dashboard':'Vista general','Exportar':'Reportes y exportación'}.get(x,x))
    st.divider()
    with st.expander('Archivos y configuración',expanded='resultado' not in st.session_state):
        maestro_file=st.file_uploader('Actualizar maestro (opcional)',type=['xlsx','csv'],
            key=f'maestro_{rev}',help='Consolidado MEDIDORES SIMEX o maestro normalizado. Se usa durante esta sesión.')
        try:
            maestro_bytes=maestro_file.getvalue() if maestro_file else None
            maestro_key=(maestro_file.name,sha256(maestro_bytes).hexdigest()) if maestro_file else ('integrado',)
            cache=st.session_state.get('maestro_cache')
            if cache is None or cache[0]!=maestro_key:
                maestro=maestro_actual(maestro_bytes,maestro_file.name) if maestro_file else maestro_actual()
                st.session_state['maestro_cache']=(maestro_key,maestro)
            else:
                maestro=cache[1]
        except Exception as e:
            st.error(f'Maestro inválido: {e}');st.stop()
        st.caption(f'{len(maestro)} medidores activos · '+('maestro cargado' if maestro_file else 'corte 03/12/2026'))
        with st.form('analisis'):
            volcado=st.file_uploader('Volcado SIMEX',type=['csv','xlsx'],key=f'volcado_{rev}')
            reactiva=st.slider('Umbral reactiva / activa (%)',0,100,50,5)
            pico=st.slider('Máximo horario / diario (%)',10,100,50,5)
            solar=st.checkbox('Alerta AGPE nocturna (kWhD)',True)
            submit=st.form_submit_button('Analizar consumos',type='primary',use_container_width=True)
    if 'resultado' in st.session_state:
        st.caption('Análisis disponible en esta sesión.')
    if st.button('Limpiar sesión',use_container_width=True):
        for k in ['resultado','reporte','individual','archivo','maestro_cache','derived']:
            st.session_state.pop(k,None)
        st.session_state['upload_rev']=rev+1
        st.rerun()
    st.caption('FM aplicado = 1 · Sin escritura en SIMEX. Los datos se procesan en la sesión de la aplicación.')
if submit:
    if volcado is None:st.error('Carga el volcado SIMEX antes de analizar.')
    else:
        try:
            with st.spinner('Validando el inventario y los registros horarios…'):
                r=analizar(volcado.getvalue(),volcado.name,maestro,reactiva,pico,solar)
            for k in ['reporte','individual','derived']:
                st.session_state.pop(k,None)
            st.session_state['resultado']=r
            st.session_state['archivo']=volcado.name
        except Exception as e:st.error(f'No se pudo procesar: {e}')
if 'resultado' not in st.session_state:
    st.subheader('Comienza un nuevo análisis')
    st.caption('El inventario inicial está incorporado. Abre Archivos y configuración en el panel lateral.')
    c1,c2,c3=st.columns(3)
    c1.metric('Inventario disponible',len(maestro))
    c2.metric('Canales de energía',4)
    c3.metric('Volcado','Pendiente')
    st.info('1. Carga el volcado SIMEX (CSV o XLSX).  2. Revisa los parámetros.  3. Selecciona Analizar consumos.')
    with st.expander('Consultar inventario inicial'):
        st.dataframe(visible(maestro),hide_index=True,use_container_width=True)
    st.stop()
r=st.session_state['resultado']; inv=r['inventario']; diario=r['diario']; dias=r['dias']
st.caption(f"Archivo analizado: {st.session_state['archivo']} | {dias[0]:%d/%m/%Y} – {dias[-1]:%d/%m/%Y} | {len(dias)} días")
st.caption('La vista usa el maestro y los parámetros del último análisis. Vuelve a pulsar Analizar si los cambias.')
k=st.columns(5)
for col,(label,val) in zip(k,[('Inventario activo',len(inv)),('Con datos',int(inv.Registros.gt(0).sum())),('Completos',int(inv.Estado.eq('COMPLETO').sum())),('Por revisar',int(inv.Estado.eq('POR REVISAR').sum())),('Sin datos',int(inv.Estado.eq('SIN DATOS').sum()))]):col.metric(label,val)
st.subheader({'Dashboard':'Vista general de operación','Exportar':'Reportes y exportación'}.get(nav,nav))
derived=st.session_state.setdefault('derived',{})
def calculo(nombre,funcion):
    if nombre not in derived:
        derived[nombre]=funcion(r)
    return derived[nombre].copy()

# Envío acotado de tablas al navegador, sin perder registros del reporte.
table_index=0
def tabla(d):
    global table_index
    table_index+=1
    d=visible(d)
    n=len(d); tam=500
    if n>tam:
        paginas=(n+tam-1)//tam
        pagina=st.selectbox(f'Página · {n:,} registros',list(range(1,paginas+1)),
                            key=f'tabla_{nav}_{table_index}')
        i=(pagina-1)*tam
        st.caption(f'Registros {i+1:,}–{min(i+tam,n):,} de {n:,}. El Excel conserva los datos del análisis.')
        d=d.iloc[i:i+tam]
    else:
        st.caption(f'{n:,} registros')
    st.dataframe(d,hide_index=True,use_container_width=True)
def fmt(x):return 'Sin datos' if pd.isna(x) else f'{x:,.3f}'.replace(',','@').replace('.',',').replace('@','.')
if nav=='Dashboard':
    a,b=st.columns([1,2]);
    with a:
        dist=inv.Estado.value_counts().rename_axis('Estado').reset_index(name='Medidores')
        grafica(px.pie(dist,names='Estado',values='Medidores',hole=.62,color='Estado',color_discrete_map=ESTADOS,title='Cobertura del período'),use_container_width=True)
    with b:
        roles=st.selectbox('Rol en la gráfica',['Principal','Respaldo','Todos (incluye respaldos)'])
        d=diario if roles.startswith('Todos') else diario[diario.Rol.str.casefold().eq(roles.casefold())]
        st.caption('Sumas por medidor; no constituyen un balance comercial neto. Los días sin datos no se imputan.')
        q=d.groupby('Canal').Energia.sum(min_count=1)
        cols=st.columns(4)
        for col,canal in zip(cols,CANALES):col.metric(canal,fmt(q.get(canal)),help='kWh para activa; kVArh para reactiva')
        g=d.groupby(['Fecha','Canal']).Energia.sum(min_count=1).reset_index()
        canal=st.selectbox('Canal de la gráfica',CANALES)
        grafica(px.bar(g[g.Canal.eq(canal)],x='Fecha',y='Energia',title=f'Energía diaria registrada · {canal}'),use_container_width=True)
    st.subheader('Evolución diaria de la cobertura')
    cd=calculo('cobertura',cobertura_diaria)
    hist=cd.groupby(['Fecha','Estado']).size().reset_index(name='Medidores')
    grafica(px.bar(hist,x='Fecha',y='Medidores',color='Estado',color_discrete_map=ESTADOS),use_container_width=True)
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
    st.download_button('Descargar seriales pendientes (.txt)',txt,'pendientes_italener.txt','text/plain',on_click='ignore')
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
            if g.Energia.notna().any():grafica(px.line(g,x=x,y='Energia',color='Canal',markers=frecuencia!='Horaria',title=f'Energía {familia.lower()}',labels={'Energia':'kWh' if familia=='Activa' else 'kVArh'}),use_container_width=True)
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
        grafica(go.Figure(go.Heatmap(z=mat.to_numpy(dtype=float),x=list(mat.columns),y=list(mat.index),colorscale=[[0,'#F1F7EF'],[.5,'#79C94B'],[1,'#163A1A']],hoverongaps=False,colorbar={'title':canal_mapa})).update_layout(xaxis_title='Hora',yaxis_title='Día'),use_container_width=True)
    if st.button('Preparar Excel de este medidor'):
        st.session_state['individual']=(med,excel_individual(r,med))
    individual=st.session_state.get('individual')
    if individual and individual[0]==med:
        st.download_button('Descargar Excel individual',individual[1],f'ITALENER_{med}.xlsx','application/vnd.openxmlformats-officedocument.spreadsheetml.sheet',on_click='ignore')
elif nav=='Reactiva':
    a=r['reactiva'];st.caption('Excedente operativo = máximo(0, Q+ − umbral × A+). Solo pares no negativos disponibles. No es una liquidación de penalizaciones.')
    st.metric('Excedente registrado (todos los roles)',fmt(a.Excedente.sum()),help='kVArh. Incluye medidores de respaldo.')
    if not a.empty:
        rank=a.groupby(['Serial','Frontera','Rol'],as_index=False).agg(Excedente=('Excedente','sum'),Horas_alerta=('Hora','count')).sort_values('Excedente',ascending=False)
        grafica(px.bar(rank.head(15).sort_values('Excedente'),x='Excedente',y='Frontera',color='Rol',orientation='h',title='15 mayores excedentes registrados'),use_container_width=True)
        tabla(rank)
    tabla(a)
elif nav=='Cobertura':
    st.subheader('Calendario de disponibilidad')
    cd=calculo('cobertura',cobertura_diaria)
    rol=st.selectbox('Rol',['Todos','Principal','Respaldo'],key='cobertura_rol')
    if rol!='Todos': cd=cd[cd.TIPO.str.casefold().eq(rol.casefold())]
    cd['Medidor']=cd.nombre_frontera+' | '+cd.serial_medidor
    cd['Dia']=cd.Fecha.dt.strftime('%Y-%m-%d')
    cd['Nivel']=cd.Estado.map({'SIN DATOS':0,'POR REVISAR':1,'COMPLETO':2})
    mat=cd.pivot(index='Medidor',columns='Dia',values='Nivel')
    if not mat.empty:
        import plotly.graph_objects as go
        fig=go.Figure(go.Heatmap(z=mat.to_numpy(dtype=float),x=list(mat.columns),y=list(mat.index),zmin=0,zmax=2,colorscale=[[0,'#C43D3D'],[.2499,'#C43D3D'],[.25,'#FF8C00'],[.7499,'#FF8C00'],[.75,'#00AC0F'],[1,'#00AC0F']],colorbar={'tickvals':[0,1,2],'ticktext':['Sin datos','Por revisar','Completo']}))
        fig.update_layout(height=max(380,min(2200,25*len(mat)+120)),xaxis_title='Fecha')
        grafica(fig,use_container_width=True)
    tabla(cd[cd.Estado.ne('COMPLETO')].drop(columns=['Nivel','Dia','Medidor']))
elif nav=='Principal / Respaldo':
    st.subheader('Conciliación diaria de medidores')
    st.caption('Emparejamiento por SIC oficial único. Solo se calculan diferencias entre registros completos. Diferencia = respaldo − principal.')
    pares=calculo('respaldos',comparar_respaldos)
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
            grafica(px.line(g,x='Fecha',y=['Energia_Principal','Energia_Respaldo'],markers=True,labels={'value':'Energía','variable':'Medidor'}),use_container_width=True)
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
    if 'reporte' in st.session_state:st.download_button('Descargar Excel',st.session_state['reporte'],f'TIC_ENERGY_ITALENER_{dias[0]:%Y%m%d}_{dias[-1]:%Y%m%d}.xlsx','application/vnd.openxmlformats-officedocument.spreadsheetml.sheet',on_click='ignore')
