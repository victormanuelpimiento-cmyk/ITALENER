"""Indicadores adicionales sin modificar las energías de SIMEX."""
import pandas as pd
import numpy as np
from io import BytesIO

def cobertura_diaria(r):
    d=r['diario'].copy()
    c=d.groupby(['_SERIAL_KEY','Fecha'],as_index=False).agg(
        Disponibles=('Energia','count'),
        Completos=('Estado',lambda x:int(x.eq('COMPLETO').sum())),
        Esperados=('Canal','size'))
    c['Estado']=np.select([c.Disponibles.eq(0),c.Completos.eq(c.Esperados)],
                          ['SIN DATOS','COMPLETO'],default='POR REVISAR')
    meta=r['inventario'][['_SERIAL_KEY','serial_medidor','nombre_frontera','TIPO']]
    return c.merge(meta,on='_SERIAL_KEY',validate='many_to_one')

def comparar_respaldos(r):
    """Solo empareja SIC oficial único por rol. No compara días incompletos."""
    inv=r['inventario'].copy()
    inv['SIC_clave']=inv['SIC'].astype(str).str.strip().str.upper()
    inv['rol_clave']=inv['TIPO'].astype(str).str.strip().str.lower()
    inv=inv[inv.SIC_clave.str.fullmatch(r'FRT[0-9]+') & inv.rol_clave.isin(['principal','respaldo'])]
    d=r['diario']
    partes=[]
    for sic,g in inv.groupby('SIC_clave'):
        p=g[g.rol_clave.eq('principal')]
        b=g[g.rol_clave.eq('respaldo')]
        if len(p)!=1 or len(b)!=1: continue
        p,b=p.iloc[0],b.iloc[0]
        cols=['Fecha','Canal','Energia','Estado']
        a=d[d['_SERIAL_KEY'].eq(p['_SERIAL_KEY'])][cols]
        z=d[d['_SERIAL_KEY'].eq(b['_SERIAL_KEY'])][cols]
        x=a.merge(z,on=['Fecha','Canal'],suffixes=('_Principal','_Respaldo'),validate='one_to_one')
        x['SIC']=sic
        x['Frontera']=p['nombre_frontera']
        x['Serial_Principal']=p['serial_medidor']
        x['Serial_Respaldo']=b['serial_medidor']
        ok=x.Estado_Principal.eq('COMPLETO') & x.Estado_Respaldo.eq('COMPLETO')
        x['Comparable']=ok
        x['Diferencia']= (x.Energia_Respaldo-x.Energia_Principal).where(ok)
        x['Diferencia_pct']=100*x.Diferencia.div(x.Energia_Principal.where(x.Energia_Principal.ne(0)))
        partes.append(x)
    cols=['SIC','Frontera','Serial_Principal','Serial_Respaldo','Fecha','Canal',
          'Energia_Principal','Energia_Respaldo','Estado_Principal','Estado_Respaldo',
          'Comparable','Diferencia','Diferencia_pct']
    return pd.concat(partes,ignore_index=True)[cols] if partes else pd.DataFrame(columns=cols)

def resumen_respaldos(pares,umbral=5):
    if pares.empty: return pd.DataFrame(columns=['SIC','Frontera','Canal','Dias_comparables','Dias_esperados','Dias_alerta','Energia_principal_comparable','Energia_respaldo_comparable','Diferencia_acumulada','Diferencia_pct'])
    x=pares.copy()
    x['P']=x.Energia_Principal.where(x.Comparable)
    x['R']=x.Energia_Respaldo.where(x.Comparable)
    x['Alerta']=x.Comparable & (x.Diferencia_pct.abs().gt(umbral) | (x.Energia_Principal.eq(0)&x.Energia_Respaldo.ne(0)))
    g=x.groupby(['SIC','Frontera','Canal'],as_index=False).agg(
        Dias_comparables=('Comparable','sum'),Dias_esperados=('Fecha','size'),
        Dias_alerta=('Alerta','sum'),Energia_principal_comparable=('P',lambda v:v.sum(min_count=1)),
        Energia_respaldo_comparable=('R',lambda v:v.sum(min_count=1)))
    g['Diferencia_acumulada']=g.Energia_respaldo_comparable-g.Energia_principal_comparable
    g['Diferencia_pct']=100*g.Diferencia_acumulada.div(g.Energia_principal_comparable.where(g.Energia_principal_comparable.ne(0)))
    return g

def comparar_periodos(r,inicio_a,fin_a,inicio_b,fin_b):
    """Compara ventanas de igual duración; solo calcula variación si ambas están completas."""
    a,b,c,d=map(pd.Timestamp,[inicio_a,fin_a,inicio_b,fin_b])
    if b<a or d<c or b-a!=d-c: raise ValueError('Seleccione dos períodos válidos de igual duración.')
    if not (b<c or d<a): raise ValueError('Los períodos no deben solaparse.')
    if a<r['dias'][0] or c<r['dias'][0] or b>r['dias'][-1] or d>r['dias'][-1]:
        raise ValueError('Los períodos deben estar dentro del volcado.')
    def agrupar(inicio,fin,sufijo):
        x=r['diario']
        x=x[x.Fecha.between(inicio,fin)].copy()
        x['Validada']=x.Energia.where(x.Estado.eq('COMPLETO'))
        return x.groupby(['_SERIAL_KEY','Serial','Frontera','Rol','Canal'],as_index=False).agg(
            **{'Energia_'+sufijo:('Validada',lambda s:s.sum(min_count=1)), 'Dias_'+sufijo:('Validada','count')})
    claves=['_SERIAL_KEY','Serial','Frontera','Rol','Canal']
    x=agrupar(a,b,'A').merge(agrupar(c,d,'B'),on=claves,validate='one_to_one')
    n=(b-a).days+1
    x['Comparable']=x.Dias_A.eq(n)&x.Dias_B.eq(n)
    x['Variacion']= (x.Energia_B-x.Energia_A).where(x.Comparable)
    x['Variacion_pct']=100*x.Variacion.div(x.Energia_A.where(x.Energia_A.ne(0)))
    return x

def excel_individual(r,clave):
    from analisis import visible
    out=BytesIO()
    with pd.ExcelWriter(out,engine='openpyxl') as w:
        for nombre,k in [('INVENTARIO','inventario'),('HORARIO','horario'),('DIARIO','diario'),('MENSUAL','mensual'),('REACTIVA','reactiva')]:
            x=r[k]
            x=visible(x[x['_SERIAL_KEY'].eq(clave)])
            x.to_excel(w,sheet_name=nombre,index=False)
            s=w.sheets[nombre]
            s.freeze_panes='A2'
            s.auto_filter.ref=s.dimensions
            from openpyxl.styles import Font,PatternFill
            from openpyxl.utils import get_column_letter
            for cell in s[1]:
                cell.font=Font(bold=True,color='FFFFFF')
                cell.fill=PatternFill('solid',fgColor='17365D')
            for j,col in enumerate(x.columns,1):
                s.column_dimensions[get_column_letter(j)].width=min(40,max(15,len(str(col))+3))
            for row in s.iter_rows(min_row=2):
                for cell in row:
                    if cell.data_type=='f': cell.data_type='s'
    return out.getvalue()
