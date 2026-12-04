from io import BytesIO
from pathlib import Path
import numpy as np
import pandas as pd
from motor import *
from openpyxl.styles import Font, PatternFill, Alignment
from openpyxl.utils import get_column_letter
from openpyxl.worksheet.table import Table, TableStyleInfo

ROOT = Path(__file__).parent
CANALES = CANALES_ESPERADOS
MAPA = {'Frontera oficial':'nombre_frontera','Serial SIMEX':'serial_medidor','Marca SIMEX':'MARCA','Rol medidor':'TIPO','SIC IMPORT':'SIC','SIC EXPORT':'SIC_EXPORT','Código SIC SIMEX':'SIC_SIMEX','Factor externo oficial':'FM (factor externo)','Integración (min)':'Integracion_min','Tipo frontera':'CLASE FRONTERA','Estado oficial':'ESTADO INVENTARIO'}
PERMITIDAS = list(MAPA.values())

def leer(datos, nombre, maestro=False):
    if nombre.lower().endswith('.xlsx'):
        x = pd.ExcelFile(BytesIO(datos))
        hoja = next((h for h in ['MEDIDORES SIMEX','Hoja1'] if h in x.sheet_names),x.sheet_names[0]) if maestro else x.sheet_names[0]
        d = pd.read_excel(x,sheet_name=hoja,dtype=str,keep_default_na=False)
    else:
        d=None
        for enc in ['utf-8-sig','cp1252']:
            try:
                candidato=pd.read_csv(BytesIO(datos),sep=None,engine='python',encoding=enc,dtype=str,keep_default_na=False)
                if candidato.shape[1]>1:
                    d=candidato;break
            except (UnicodeError,pd.errors.ParserError):pass
        if d is None: raise ValueError('No se pudo interpretar el CSV.')
    d.columns=[limpiar_nombre_columna(c) for c in d.columns]
    return d

def maestro_actual(datos=None,nombre='maestro_italener.csv'):
    d=leer(datos if datos is not None else (ROOT/'maestro_italener.csv').read_bytes(),nombre,True).rename(columns=MAPA)
    if d.columns.duplicated().any(): raise ValueError('Encabezados duplicados en el maestro.')
    if not {'serial_medidor','nombre_frontera'}.issubset(d): raise ValueError('Use el consolidado MEDIDORES SIMEX o un maestro con serial_medidor y nombre_frontera.')
    d=d[[c for c in PERMITIDAS if c in d]].copy()
    if 'ESTADO INVENTARIO' in d: d=d[d['ESTADO INVENTARIO'].str.strip().str.upper().eq('ACTIVO')].copy()
    for c in PERMITIDAS:
        if c not in d:d[c]=''
    d['serial_medidor']=d['serial_medidor'].map(normalizar_serial_visible)
    d['_SERIAL_KEY']=d['serial_medidor'].map(normalizar_serial_clave)
    d=d[d['_SERIAL_KEY'].ne('')].reset_index(drop=True)
    if d.empty or d['_SERIAL_KEY'].duplicated().any(): raise ValueError('Maestro vacío o con seriales duplicados normalizados.')
    return d

def analizar(datos,nombre,maestro,reactiva=50,pico=50,solar=True):
    raw=leer(datos,nombre)
    c=detectar_columnas(raw)
    if not c: raise ValueError('Volcado sin fecha, serial, canal o columnas horarias.')
    # Solo se procesan columnas energéticas conocidas; no se exportan credenciales.
    keep=list(dict.fromkeys([v for k,v in c.items() if k!='horas' and v is not None]+c['horas']+[v for v in raw if v.lower()=='intervalos']))
    raw=raw[keep].rename(columns={v:'Intervalos' for v in raw if v.lower()=='intervalos'})
    d=preparar_columnas_y_claves(raw,c)
    fechas=d['_FECHA_DT'].dropna()
    if fechas.empty:raise ValueError('El volcado no contiene fechas válidas.')
    dias=pd.date_range(fechas.min(),fechas.max(),freq='D')
    if len(dias)>366:raise ValueError('Cargue un período máximo de 366 días por análisis.')
    m=maestro.set_index('_SERIAL_KEY'); horas=c['horas']
    coincide=d['_SERIAL_KEY'].isin(m.index)
    fuera=d.loc[~coincide,[c['serialno'],c['fecha'],c['idvar']]].copy()
    validos,control=preparar_consumos_validos(d.loc[coincide],c,maestro)
    # Matriz larga: los NaN permanecen ausentes, no se convierten en ceros medidos.
    largo=validos.melt(id_vars=['_SERIAL_KEY','_FECHA_DT','_IDVAR_NORM'],value_vars=horas,var_name='Hora',value_name='Energia')
    largo['Hora']=largo['Hora'].astype(int)
    largo['FechaHora']=largo['_FECHA_DT']+pd.to_timedelta(largo['Hora'],unit='h')
    largo['Serial']=largo['_SERIAL_KEY'].map(m['serial_medidor']);largo['Frontera']=largo['_SERIAL_KEY'].map(m['nombre_frontera'])
    largo['Rol']=largo['_SERIAL_KEY'].map(m['TIPO'])
    largo['Canal']=largo['_IDVAR_NORM']
    # Una fila por medidor, día y canal esperado, incluso en días sin datos.
    base=pd.MultiIndex.from_product([m.index,dias,CANALES],names=['_SERIAL_KEY','Fecha','Canal']).to_frame(index=False)
    v=validos.assign(Fecha=validos['_FECHA_DT'],Canal=validos['_IDVAR_NORM'],Energia=validos[horas].sum(axis=1,min_count=1))
    base=base.merge(v[['_SERIAL_KEY','Fecha','Canal','Energia','_HORAS_VALIDAS','_CONTROL_INTERVALOS','_NEGATIVOS']],how='left',on=['_SERIAL_KEY','Fecha','Canal'])
    base['Estado']=np.select([base['_HORAS_VALIDAS'].isna(),base['_NEGATIVOS'].gt(0),base['_HORAS_VALIDAS'].lt(24),base['_CONTROL_INTERVALOS'].ne('COMPLETO')],['SIN DATOS','NEGATIVOS','HORAS INCOMPLETAS','INTERVALOS POR REVISAR'],default='COMPLETO')
    base['Serial']=base['_SERIAL_KEY'].map(m['serial_medidor']);base['Frontera']=base['_SERIAL_KEY'].map(m['nombre_frontera']);base['Rol']=base['_SERIAL_KEY'].map(m['TIPO'])
    estado=base.groupby('_SERIAL_KEY').agg(Registros=('Energia','count'),Completos=('Estado',lambda s:s.eq('COMPLETO').sum()),Esperados=('Estado','size')).reset_index()
    estado['Estado']=np.select([estado.Registros.eq(0),estado.Completos.eq(estado.Esperados)],['SIN DATOS','COMPLETO'],default='POR REVISAR')
    inventario=maestro.merge(estado,on='_SERIAL_KEY');inventario['Cobertura']=inventario.Registros/inventario.Esperados
    ult=base[base.Fecha.eq(dias[-1])].groupby('_SERIAL_KEY').Energia.count();inventario['Canales_ultimo_dia']=inventario['_SERIAL_KEY'].map(ult)
    ult_completos=base[base.Fecha.eq(dias[-1])].groupby('_SERIAL_KEY').Estado.agg(lambda x:x.eq('COMPLETO').sum())
    inventario['Canales_completos_ultimo_dia']=inventario['_SERIAL_KEY'].map(ult_completos)
    pendientes=inventario[inventario.Canales_completos_ultimo_dia.lt(4)].copy()
    mensual=base.assign(Mes=base.Fecha.dt.strftime('%Y-%m')).groupby(['_SERIAL_KEY','Serial','Frontera','Rol','Mes','Canal'],dropna=False).agg(Energia=('Energia',lambda s:s.sum(min_count=1)),Dias_con_datos=('Energia','count'),Dias_esperados=('Fecha','size')).reset_index()
    # Reactiva: solo pares disponibles y no negativos; no es una liquidación regulatoria.
    pares=largo.pivot(index=['_SERIAL_KEY','FechaHora','Hora'],columns='Canal',values='Energia').reset_index()
    for canal in CANALES:
        if canal not in pares:pares[canal]=np.nan
    aptos=pares.kWhD.ge(0)&pares.kVarhD.ge(0)
    pares['Umbral']=pares.kWhD*reactiva/100
    pares['Excedente']= (pares.kVarhD-pares.Umbral).clip(lower=0).where(aptos)
    alertas=pares[pares.Excedente.gt(0)].copy()
    alertas['Serial']=alertas['_SERIAL_KEY'].map(m['serial_medidor']);alertas['Frontera']=alertas['_SERIAL_KEY'].map(m['nombre_frontera']);alertas['Rol']=alertas['_SERIAL_KEY'].map(m['TIPO'])
    # Validación horaria: pico solo con 24 horas numéricas no negativas y total positivo.
    total=largo.groupby(['_SERIAL_KEY','_FECHA_DT','Canal']).Energia.transform('sum')
    count=largo.groupby(['_SERIAL_KEY','_FECHA_DT','Canal']).Energia.transform('count')
    minv=largo.groupby(['_SERIAL_KEY','_FECHA_DT','Canal']).Energia.transform('min')
    flags=[]
    def flag(mask,tipo):
        a=largo.loc[mask,['Serial','Frontera','Rol','FechaHora','Canal','Energia']].copy();a['Alerta']=tipo;flags.append(a)
    flag(largo.Energia.lt(0),'ENERGÍA NEGATIVA')
    flag(count.eq(24)&minv.ge(0)&total.gt(0)&largo.Energia.gt(total*pico/100),'PICO HORARIO')
    if solar:
        agpe=largo['_SERIAL_KEY'].map(m['CLASE FRONTERA']).str.upper().eq('AGPE')
        flag(agpe&largo.Canal.eq('kWhD')&((largo.Hora<6)|(largo.Hora>=18))&largo.Energia.gt(0),'AGPE NOCTURNA / VALIDAR SENTIDO')
    novedades=pd.concat(flags,ignore_index=True)
    control=control[[c['fecha'],c['serialno'],c['idvar'],'_HORAS_VALIDAS','_NEGATIVOS','_INTERVALOS','_INTERVALOS_ESPERADOS','_CONTROL_INTERVALOS','_CONTROL']].rename(columns=lambda x:x.lstrip('_'))
    resumen=pd.DataFrame({'Indicador':['Medidores activos','Con datos en período','Completos en período','Por revisar','Sin datos en período','Inicio','Fin','Umbral reactiva (%)','Pico horario (%)','FM aplicado','Filas fuera del maestro'],'Valor':[len(m),int(estado.Registros.gt(0).sum()),int(estado.Estado.eq('COMPLETO').sum()),int(estado.Estado.eq('POR REVISAR').sum()),int(estado.Estado.eq('SIN DATOS').sum()),str(dias[0].date()),str(dias[-1].date()),reactiva,pico,1,len(fuera)]})
    return dict(resumen=resumen,inventario=inventario,pendientes=pendientes,diario=base,mensual=mensual,horario=largo,reactiva=alertas,novedades=novedades,control=control,fuera=fuera,dias=dias)

def visible(d):return d[[c for c in d if not str(c).startswith('_')]].copy()

def excel(r):
    from indicadores import cobertura_diaria, comparar_respaldos, resumen_respaldos
    r=dict(r)
    r['cobertura']=cobertura_diaria(r)
    r['pares']=comparar_respaldos(r)
    r['respaldo']=resumen_respaldos(r['pares'],5)
    out=BytesIO()
    hojas={'INDICADORES':'resumen','INVENTARIO':'inventario','PENDIENTES_ULTIMO_DIA':'pendientes','CONSUMOS_DIARIOS':'diario','RESUMEN_MENSUAL':'mensual','ALERTAS_REACTIVA':'reactiva','NOVEDADES':'novedades','CONTROL_FILAS':'control','FUERA_MAESTRO':'fuera','MATRIZ_HORARIA':'horario','COBERTURA_DIARIA':'cobertura','COMPARACION_RESPALDOS':'pares','RESUMEN_RESPALDOS_5_PCT':'respaldo'}
    with pd.ExcelWriter(out,engine='openpyxl') as w:
        for hoja,k in hojas.items():
            d=visible(r[k])
            if len(d)>1048575: raise ValueError('Reporte excede el máximo de filas Excel; reduzca el período.')
            d.to_excel(w,sheet_name=hoja,index=False)
            s=w.sheets[hoja];s.freeze_panes='A2';s.sheet_view.showGridLines=False;s.row_dimensions[1].height=30
            for cell in s[1]:cell.fill=PatternFill('solid',fgColor='17365D');cell.font=Font(bold=True,color='FFFFFF');cell.alignment=Alignment(wrap_text=True,vertical='center')
            if len(d):
                t=Table(displayName='T_'+hoja,ref=s.dimensions);t.tableStyleInfo=TableStyleInfo(name='TableStyleMedium2',showRowStripes=True);s.add_table(t)
            for j,col in enumerate(d.columns,1):
                s.column_dimensions[get_column_letter(j)].width=min(42,max(13,len(str(col))+3,*(len(str(v))+2 for v in d[col].head(100))))
                for (cell,) in s.iter_rows(min_row=2,min_col=j,max_col=j):
                    # Neutraliza fórmulas procedentes de archivos de entrada.
                    if cell.data_type=='f':cell.data_type='s'
                    if 'serial' in col.lower():cell.number_format='@'
                    elif col=='Cobertura':cell.number_format='0.0%'
                    elif isinstance(cell.value,float):cell.number_format='#,##0.000'
    return out.getvalue()
