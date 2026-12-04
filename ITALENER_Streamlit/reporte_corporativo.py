"""Exportación corporativa TIC ENERGY / CGM. No modifica las energías de entrada."""
from io import BytesIO
from datetime import datetime
from zoneinfo import ZoneInfo
import pandas as pd
import numpy as np
from openpyxl.styles import Font, PatternFill, Alignment
from openpyxl.utils import get_column_letter
from openpyxl.worksheet.table import Table, TableStyleInfo
from openpyxl.formatting.rule import FormulaRule
from openpyxl.chart import BarChart, Reference

NAVY='17365D'
BLUE='2F75B5'
TEAL='007F86'
LIGHT='EAF2F8'
COLORS={'COMPLETO':'E2F0D9','LEÍDO':'E2F0D9','POR REVISAR':'FFF2CC','LECTURA INCOMPLETA':'FFF2CC','SIN DATOS':'F4CCCC','NEGATIVOS':'F4CCCC','HORAS INCOMPLETAS':'FFF2CC','INTERVALOS POR REVISAR':'FFF2CC'}
CANALES=['kWhD','kWhR','kVarhD','kVarhR']

def tablas_reporte(r):
    from indicadores import cobertura_diaria, comparar_respaldos, resumen_respaldos
    inv=r['inventario'].copy()
    meta=inv.set_index('_SERIAL_KEY')
    d=r['diario'].copy()
    d['SIC']=d['_SERIAL_KEY'].map(meta.SIC)
    h=r['horario'].copy()
    h['SIC']=h['_SERIAL_KEY'].map(meta.SIC)
    h['Fecha']=h.FechaHora.dt.normalize()
    keys=['Fecha','SIC','Serial','Frontera','Rol','Canal']
    matriz=h.pivot(index=keys,columns='Hora',values='Energia').reset_index().reindex(columns=keys+list(range(24)))
    matriz.columns=[str(c) for c in matriz.columns]
    matriz=matriz.rename(columns=dict(zip(keys,['FECHA','SIC','SERIALNO','nombre_frontera','FUNCIONALIDAD','IDVAR'])))
    diario=d.rename(columns={'Serial':'SerialNo','Frontera':'Nombre_Frontera','Energia':'Energia_Diaria','_HORAS_VALIDAS':'Horas_Validas','_NEGATIVOS':'Horas_Negativas','_CONTROL_INTERVALOS':'Estado_Intervalos','_INTERVALOS':'Intervalos','_INTERVALOS_ESPERADOS':'Intervalos_Esperados','Estado':'Estado_Consumo'})
    diario=diario.reindex(columns=['Fecha','SerialNo','Nombre_Frontera','SIC','Rol','Canal','Energia_Diaria','Horas_Validas','Intervalos','Intervalos_Esperados','Estado_Intervalos','Horas_Negativas','Estado_Consumo'])
    a=r['reactiva'].copy()
    a['Fecha']=a.FechaHora.dt.normalize()
    a['SIC']=a['_SERIAL_KEY'].map(meta.SIC)
    detalle=a.rename(columns={'Serial':'SerialNo','Frontera':'Nombre_Frontera','Excedente':'Diferencia','Umbral':'Umbral_reactiva'})
    detalle=detalle.reindex(columns=['Fecha','SerialNo','Nombre_Frontera','SIC','Rol','Hora','kVarhD','kWhD','Umbral_reactiva','Diferencia'])
    alertas=detalle.groupby(['Fecha','SerialNo','Nombre_Frontera','SIC','Rol'],dropna=False,as_index=False).agg(Horas_Alerta=('Hora','count'),Lista_Horas=('Hora',lambda s:', '.join(f'{int(x):02d}' for x in sorted(s))),Max_Diferencia=('Diferencia','max'),Excedente_total=('Diferencia','sum'))
    cobertura=cobertura_diaria(r)
    rows=[]
    for (clave,fecha),g in d.groupby(['_SERIAL_KEY','Fecha']):
        rows.append({'_SERIAL_KEY':clave,'Fecha':fecha,'Canales_Presentes':', '.join(g.loc[g.Energia.notna(),'Canal']), 'Canales_Faltantes':', '.join(g.loc[g.Energia.isna(),'Canal']), 'Canales_Por_Revisar':', '.join(g.loc[g.Estado.ne('COMPLETO') & g.Energia.notna(),'Canal'])})
    diag=pd.DataFrame(rows)
    diag=diag.merge(cobertura,on=['_SERIAL_KEY','Fecha'],validate='one_to_one')
    diag['SIC']=diag['_SERIAL_KEY'].map(meta.SIC)
    diag=diag.rename(columns={'serial_medidor':'SerialNo','nombre_frontera':'Nombre_Frontera'})
    dias=cobertura.groupby('_SERIAL_KEY').agg(Dias_Con_Datos=('Disponibles',lambda s:s.gt(0).sum()),Dias_Completos=('Estado',lambda s:s.eq('COMPLETO').sum()),Dias_Por_Revisar=('Estado',lambda s:s.eq('POR REVISAR').sum()),Dias_Sin_Datos=('Estado',lambda s:s.eq('SIN DATOS').sum())).reset_index()
    fechas=d[d.Energia.notna()].groupby('_SERIAL_KEY').Fecha.agg(Primera_Lectura='min',Ultima_Lectura='max').reset_index()
    resumen=inv.merge(dias,on='_SERIAL_KEY').merge(fechas,on='_SERIAL_KEY',how='left').rename(columns={'Estado':'Estado_General'})
    kpi=a.groupby('_SERIAL_KEY').agg(Dias_Alerta=('Fecha','nunique'),Horas_Alerta=('Hora','count'),Max_Diferencia=('Excedente','max'),Excedente_total=('Excedente','sum')).reset_index()
    resumen=resumen.merge(kpi,on='_SERIAL_KEY',how='left')
    resumen[['Dias_Alerta','Horas_Alerta','Max_Diferencia','Excedente_total']]=resumen[['Dias_Alerta','Horas_Alerta','Max_Diferencia','Excedente_total']].fillna(0)
    m=r['mensual'].copy()
    idx=['_SERIAL_KEY','Mes']
    mensual=m[idx].drop_duplicates()
    for canal in CANALES:
        x=m[m.Canal.eq(canal)][idx+['Energia','Dias_con_datos','Dias_esperados']].copy()
        x['Prom_Diario_'+canal]=x.Energia.div(x.Dias_con_datos.where(x.Dias_con_datos.gt(0)))
        x=x.rename(columns={'Energia':'Total_Mensual_'+canal,'Dias_con_datos':'Dias_'+canal,'Dias_esperados':'Dias_esperados_'+canal})
        mensual=mensual.merge(x,on=idx,how='left',validate='one_to_one')
    cm=cobertura.assign(Mes=cobertura.Fecha.dt.strftime('%Y-%m')).groupby(idx).agg(Dias_Con_Datos=('Disponibles',lambda s:s.gt(0).sum()),Dias_Completos=('Estado',lambda s:s.eq('COMPLETO').sum()),Dias_Por_Revisar=('Estado',lambda s:s.eq('POR REVISAR').sum()),Dias_Sin_Datos=('Estado',lambda s:s.eq('SIN DATOS').sum())).reset_index()
    mensual=mensual.merge(cm,on=idx,validate='one_to_one')
    mensual['Estado_Lectura']=np.select([mensual.Dias_Con_Datos.eq(0),mensual.Dias_Completos.eq(mensual.Dias_Con_Datos+mensual.Dias_Sin_Datos)],['SIN DATOS','COMPLETO'],default='POR REVISAR')
    am=a.assign(Mes=a.Fecha.dt.strftime('%Y-%m')).groupby(idx).agg(Dias_Problema=('Fecha','nunique'),Horas_Problema=('Hora','count'),Max_Diferencia=('Excedente','max'),Excedente_total=('Excedente','sum')).reset_index()
    mensual=mensual.merge(am,on=idx,how='left')
    mensual[['Dias_Problema','Horas_Problema','Max_Diferencia','Excedente_total']]=mensual[['Dias_Problema','Horas_Problema','Max_Diferencia','Excedente_total']].fillna(0)
    mensual['Porcentaje_Dias_Problema']=mensual.Dias_Problema.div(mensual.Dias_Con_Datos.where(mensual.Dias_Con_Datos.gt(0)))
    campos=[c for c in ['_SERIAL_KEY','nombre_frontera','serial_medidor','MARCA','TIPO','SIC','SIC_EXPORT','FM (factor externo)','Integracion_min','CLASE FRONTERA'] if c in inv]
    mensual=inv[campos].merge(mensual,on='_SERIAL_KEY',validate='one_to_many').rename(columns={'Mes':'MES'})
    pendientes=r['pendientes'].copy()
    pendientes['Fecha_Corte']=r['dias'][-1]
    pendientes['Motivo']=np.where(pendientes.Canales_ultimo_dia.eq(0),'SIN DATOS ÚLTIMO DÍA','CANALES O INTERVALOS POR REVISAR')
    pares=comparar_respaldos(r)
    return {'DATOS_FILTRADOS':matriz,'CONSUMOS_DIARIOS':diario,'CONTROL_FILAS':r['control'],'RESUMEN_MEDIDORES':resumen,'RESUMEN_MENSUAL':mensual,'ALERTAS_DETALLE':detalle,'RESUMEN_ALERTAS_DIA':alertas,'DIAGNOSTICO_CANALES':diag,'MEDIDORES_NO_LEIDOS':pendientes,'COBERTURA_DIARIA':cobertura,'COMPARACION_RESPALDOS':pares,'RESUMEN_RESPALDOS_5_PCT':resumen_respaldos(pares,5),'NOVEDADES':r['novedades'],'FUERA_MAESTRO':r['fuera'],'MATRIZ_HORARIA':r['horario']}

def encabezado(s,titulo,subtitulo,n=8):
    for row,text,color,size in [(1,'TIC ENERGY  |  CGM',NAVY,20),(2,titulo,BLUE,15),(3,subtitulo,TEAL,10)]:
        s.merge_cells(start_row=row,start_column=1,end_row=row,end_column=n)
        c=s.cell(row,1,text)
        for col in range(1,n+1):s.cell(row,col).fill=PatternFill('solid',fgColor=color)
        c.font=Font(name='Arial',size=size,bold=True,color='FFFFFF')
        c.alignment=Alignment(vertical='center',indent=1)
        s.row_dimensions[row].height=30 if row==1 else 24
    s.sheet_view.showGridLines=False
    s.sheet_properties.pageSetUpPr.fitToPage=True
    s.oddFooter.center.text='TIC ENERGY | CGM | ITALENER'
    s.oddFooter.right.text='Página &P de &N'

def portada(w,r):
    s=w.book.create_sheet('INDICADORES',0)
    encabezado(s,'REPORTE DE MEDICIÓN Y CONSUMOS | ITALENER',f"Período: {r['dias'][0]:%d/%m/%Y} – {r['dias'][-1]:%d/%m/%Y}",8)
    for c,width in {'A':37,'B':23,'C':4,'D':27,'E':18,'F':16,'G':16,'H':16}.items():s.column_dimensions[c].width=width
    inv=r['inventario']
    items=[('Medidores activos',len(inv)),('Medidores con datos',int(inv.Registros.gt(0).sum())),('Medidores completos',int(inv.Estado.eq('COMPLETO').sum())),('Medidores por revisar',int(inv.Estado.eq('POR REVISAR').sum())),('Medidores sin datos',int(inv.Estado.eq('SIN DATOS').sum())),('Cobertura de medidores',float(inv.Registros.gt(0).mean())),('Pendientes último día',len(r['pendientes'])),('Horas con alerta reactiva',len(r['reactiva'])),('FM aplicado al volcado',1),('Generado (Colombia)',datetime.now(ZoneInfo('America/Bogota')).replace(tzinfo=None))]
    for col,val in [(1,'INDICADOR'),(2,'VALOR'),(4,'ESTADO'),(5,'MEDIDORES')]:
        c=s.cell(5,col,val);c.fill=PatternFill('solid',fgColor=NAVY);c.font=Font(bold=True,color='FFFFFF')
    for i,(label,val) in enumerate(items,6):
        s.cell(i,1,label);c=s.cell(i,2,val)
        for j in (1,2):s.cell(i,j).fill=PatternFill('solid',fgColor=LIGHT if i%2==0 else 'FFFFFF')
        if label=='Cobertura de medidores':c.number_format='0.00%'
        if isinstance(val,datetime):c.number_format='dd/mm/yyyy hh:mm'
    for i,estado in enumerate(['COMPLETO','POR REVISAR','SIN DATOS'],6):
        s.cell(i,4,estado);s.cell(i,5,int(inv.Estado.eq(estado).sum()))
        for j in (4,5):s.cell(i,j).fill=PatternFill('solid',fgColor=COLORS[estado])
    ch=BarChart();ch.type='bar';ch.title='Estado de la medición';ch.legend=None
    ch.add_data(Reference(s,min_col=5,min_row=5,max_row=8),titles_from_data=True)
    ch.set_categories(Reference(s,min_col=4,min_row=6,max_row=8));ch.width=17;ch.height=8
    s.add_chart(ch,'D10')
    s.merge_cells('A17:B17');s['A17']='ENERGÍA REGISTRADA | PRINCIPALES';s['A17'].fill=PatternFill('solid',fgColor=TEAL);s['A17'].font=Font(bold=True,color='FFFFFF')
    q=r['diario'][r['diario'].Rol.str.strip().str.casefold().eq('principal')].groupby('Canal').Energia.sum(min_count=1)
    for i,canal in enumerate(CANALES,18):
        s.cell(i,1,canal+' ('+('kWh' if canal.startswith('kWh') else 'kVArh')+')')
        v=q.get(canal);s.cell(i,2,None if pd.isna(v) else float(v)).number_format='#,##0.000'
    s.merge_cells('A26:H26');s['A26']='Fuente: volcado SIMEX y maestro vigente. Energía registrada, no balance comercial neto.'
    s.merge_cells('A27:H27');s['A27']='Celdas vacías = sin dato válido; cero = valor registrado. No se imputan consumos ni se reaplica el FM.'
    s.merge_cells('A28:H28');s['A28']='Reporte operativo CGM • Las alertas de reactiva no constituyen liquidación tarifaria.'
    for i in (26,27,28):s.cell(i,1).font=Font(italic=True,color=NAVY,size=10)
    s.sheet_properties.tabColor=NAVY
    s.sheet_view.zoomScale=85
    s.freeze_panes='A6'

def excel_corporativo(r):
    out=BytesIO()
    with pd.ExcelWriter(out,engine='openpyxl') as w:
        portada(w,r)
        for hoja,raw in tablas_reporte(r).items():
            d=raw[[c for c in raw if not str(c).startswith('_')]].copy()
            if len(d)>1048571:
                if hoja=='MATRIZ_HORARIA': continue  # DATOS_FILTRADOS conserva las 24 horas en formato ancho.
                raise ValueError('Reporte excede el límite de Excel. Reduzca el período.')
            d.columns=d.columns.map(str)
            d.to_excel(w,sheet_name=hoja,index=False,startrow=4)
            s=w.sheets[hoja]
            encabezado(s,hoja.replace('_',' '),f"ITALENER · {r['dias'][0]:%d/%m/%Y} a {r['dias'][-1]:%d/%m/%Y}",max(1,min(8,len(d.columns))))
            s.freeze_panes='G6' if hoja=='DATOS_FILTRADOS' else 'B6'
            s.sheet_properties.tabColor=TEAL if hoja in ['RESUMEN_MEDIDORES','RESUMEN_MENSUAL','MEDIDORES_NO_LEIDOS'] else BLUE
            s.row_dimensions[5].height=32
            for c in s[5]:
                c.fill=PatternFill('solid',fgColor=NAVY);c.font=Font(bold=True,color='FFFFFF',name='Arial',size=10);c.alignment=Alignment(wrap_text=True,vertical='center',horizontal='center')
            if len(d):
                end=get_column_letter(len(d.columns))
                ref=f'A5:{end}{len(d)+5}'
                t=Table(displayName='T_'+hoja,ref=ref)
                t.tableStyleInfo=TableStyleInfo(name='TableStyleMedium2',showRowStripes=True)
                s.add_table(t)
                s.print_title_rows='1:5'
                s.sheet_format.defaultRowHeight=16
                for j,col in enumerate(d.columns,1):
                    letra=get_column_letter(j)
                    for (c,) in s.iter_rows(min_row=6,min_col=j,max_col=j,max_row=len(d)+5):
                        if c.data_type=='f':c.data_type='s'
                        if 'serial' in col.lower():c.number_format='@'
                        elif isinstance(c.value,datetime):c.number_format='dd/mm/yyyy hh:mm' if 'hora' in col.lower() else 'dd/mm/yyyy'
                        elif col.startswith('Porcentaje') or col=='Cobertura':c.number_format='0.0%'
                        elif isinstance(c.value,float):c.number_format='#,##0.000'
                    if col.lower().startswith('estado'):
                        for estado,color in COLORS.items():
                            s.conditional_formatting.add(f'{letra}6:{letra}{len(d)+5}',FormulaRule(formula=[f'{letra}6="{estado}"'],fill=PatternFill('solid',fgColor=color)))
            for j,col in enumerate(d.columns,1):
                ancho=min(44,max(12,len(col)+2,*(len(str(v))+2 for v in d[col].head(80))))
                if col.isdigit():ancho=12
                if 'frontera' in col.lower():ancho=42
                if 'serial' in col.lower():ancho=max(19,ancho)
                s.column_dimensions[get_column_letter(j)].width=ancho
            # Resaltar en la matriz únicamente las horas de reactiva con alerta real.
            if hoja=='DATOS_FILTRADOS' and len(d):
                alertas=r['reactiva']
                keys=set(zip(alertas.FechaHora.dt.normalize(),alertas.Serial,alertas.Hora))
                for i,(fecha,serial,canal) in enumerate(zip(d['FECHA'],d['SERIALNO'],d['IDVAR']),6):
                    if canal!='kVarhD':continue
                    for h in range(24):
                        if (pd.Timestamp(fecha),serial,h) in keys:
                            s.cell(i,7+h).fill=PatternFill('solid',fgColor='F4CCCC')
            s.sheet_view.zoomScale=85
            s.sheet_properties.pageSetUpPr.fitToPage=True
            s.page_setup.orientation='landscape'
            s.page_setup.fitToWidth=1
            s.page_setup.fitToHeight=0
    return out.getvalue()
