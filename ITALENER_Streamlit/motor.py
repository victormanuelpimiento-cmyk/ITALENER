# Motor adaptado del analizador ITALENER original.
import re
import pandas as pd
import numpy as np
CANALES_ESPERADOS = ["kWhD", "kWhR", "kVarhD", "kVarhR"]
CANALES_REQUERIDOS_ALERTA = ["kWhD", "kVarhD"]

def limpiar_nombre_columna(valor):
    """Limpia BOM, espacios y caracteres invisibles del nombre de columna."""
    return str(valor).replace("\ufeff", "").replace("\xa0", " ").strip()

def normalizar_serial_visible(valor):
    """
    Normaliza el serial para mostrarlo sin eliminar ceros a la izquierda.
    Corrige espacios y valores numéricos importados por Excel como '12345.0'.
    """
    if pd.isna(valor):
        return ""

    serial = str(valor).replace("\xa0", " ").strip()
    serial = re.sub(r"\s+", "", serial)

    if re.fullmatch(r"\d+\.0+", serial):
        serial = serial.split(".")[0]

    if serial.lower() in {"", "nan", "none", "nat", "null"}:
        return ""

    return serial.upper()

def normalizar_serial_clave(valor):
    """
    Genera una clave de comparación robusta.

    Ejemplo:
      '0101249012176' y '101249012176.0' se comparan como el mismo serial.

    El serial original se conserva para mostrarlo en el reporte.
    """
    serial = normalizar_serial_visible(valor)
    if not serial:
        return ""

    if serial.isdigit():
        return serial.lstrip("0") or "0"

    return serial

def normalizar_idvar(valor):
    """Normaliza los nombres de los cuatro canales de energía."""
    texto = str(valor).replace("\xa0", " ").strip().lower()
    texto = re.sub(r"[\s_\-]+", "", texto)

    mapa = {
        "kwhd": "kWhD",
        "kwhr": "kWhR",
        "kvarhd": "kVarhD",
        "kvarhr": "kVarhR",
    }
    return mapa.get(texto, str(valor).strip())

def normalizar_sic(valor):
    """Normaliza el código SIC/FRT para cruces de respaldo."""
    texto = str(valor).replace("\xa0", " ").strip().upper()
    texto = re.sub(r"\s+", "", texto)
    if texto.lower() in {"", "nan", "none", "nat", "null"}:
        return ""
    return texto

def normalizar_funcionalidad(valor):
    """Normaliza Principal/Respaldo/AGPE para cruces seguros."""
    texto = str(valor).replace("\xa0", " ").strip().lower()
    texto = re.sub(r"\s+", " ", texto)
    if texto in {"", "nan", "none", "nat", "null"}:
        return ""
    return texto

def preparar_columnas_y_claves(df, columnas):
    """Agrega columnas internas normalizadas sin alterar la información original."""
    salida = df.copy()
    salida[columnas["serialno"]] = salida[columnas["serialno"]].map(normalizar_serial_visible)
    salida["_SERIAL_ORIGINAL_KEY"] = salida[columnas["serialno"]].map(normalizar_serial_clave)
    salida["_SERIAL_KEY"] = salida["_SERIAL_ORIGINAL_KEY"]
    salida["_IDVAR_NORM"] = salida[columnas["idvar"]].map(normalizar_idvar)
    salida["_FECHA_DT"] = pd.to_datetime(
        salida[columnas["fecha"]], dayfirst=True, errors="coerce"
    ).dt.normalize()

    col_sic = columnas.get("sic")
    col_func = columnas.get("funcionalidad")
    salida["_SIC_KEY"] = (
        salida[col_sic].map(normalizar_sic) if col_sic and col_sic in salida.columns else ""
    )
    salida["_FUNC_KEY"] = (
        salida[col_func].map(normalizar_funcionalidad)
        if col_func and col_func in salida.columns
        else ""
    )
    salida["_MATCH_SOURCE"] = "SIN COINCIDENCIA"
    return salida

def detectar_columnas(df):
    """Detecta fecha, serial, IDVAR y horas, conservando el tipo real del encabezado."""
    columnas = {
        "fecha": None,
        "serialno": None,
        "idvar": None,
        "funcionalidad": None,
        "sic": None,
        "horas": [],
    }

    for col in df.columns:
        nombre = limpiar_nombre_columna(col)
        nombre_lower = nombre.lower()

        if columnas["fecha"] is None and ("fecha" in nombre_lower or nombre_lower == "date"):
            columnas["fecha"] = col
        elif columnas["serialno"] is None and (
            "serial" in nombre_lower or "serno" in nombre_lower
        ):
            columnas["serialno"] = col
        elif columnas["idvar"] is None and "idvar" in nombre_lower:
            columnas["idvar"] = col
        elif columnas["funcionalidad"] is None and "funcionalidad" in nombre_lower:
            columnas["funcionalidad"] = col
        elif columnas["sic"] is None and nombre_lower in {"sic", "codigo_sic", "código_sic"}:
            columnas["sic"] = col
        elif nombre.isdigit() and 0 <= int(nombre) <= 23:
            columnas["horas"].append(col)

    columnas["horas"] = sorted(columnas["horas"], key=lambda x: int(str(x).strip()))

    faltantes = [k for k in ["fecha", "serialno", "idvar"] if columnas[k] is None]
    if faltantes:
        print("❌ No se detectaron columnas obligatorias: " + ", ".join(faltantes))
        return None

    if len(columnas["horas"]) != 24:
        raise ValueError("El volcado debe contener las 24 columnas horarias (0 a 23).")

    print("✅ Estructura detectada")
    print(f"   • Fecha: {columnas['fecha']}")
    print(f"   • Serial: {columnas['serialno']}")
    print(f"   • IDVAR: {columnas['idvar']}")
    print(f"   • Horas detectadas: {len(columnas['horas'])}")
    return columnas

def preparar_consumos_validos(df, columnas, maestro):
    """Devuelve consumos válidos y diagnóstico; no imputa energía ni duplica totales."""
    d = df.copy()
    horas = columnas["horas"]
    for h in horas:
        d[h] = pd.to_numeric(d[h].astype(str).str.strip().str.replace(",", ".", regex=False), errors="coerce")
    d["_HORAS_VALIDAS"] = d[horas].notna().sum(axis=1)
    d["_NEGATIVOS"] = d[horas].lt(0).sum(axis=1)
    d["_INTERVALOS"] = pd.to_numeric(d.get("Intervalos", pd.Series(index=d.index, dtype=float)), errors="coerce")
    integracion = pd.to_numeric(maestro.set_index("_SERIAL_KEY").get("Integracion_min", pd.Series(dtype=float)), errors="coerce")
    d["_INTERVALOS_ESPERADOS"] = d["_SERIAL_KEY"].map(integracion.map({15:96, 30:48, 60:24, 5:288, 10:144}))
    d["_CONTROL_INTERVALOS"] = np.select([
        d["_INTERVALOS_ESPERADOS"].isna() | d["_INTERVALOS"].isna(),
        d["_INTERVALOS"].eq(d["_INTERVALOS_ESPERADOS"]) | (d["_INTERVALOS"].eq(97) & d["_INTERVALOS_ESPERADOS"].eq(96)),
        d["_INTERVALOS"].lt(d["_INTERVALOS_ESPERADOS"])],
        ["NO VERIFICABLE", "COMPLETO", "INCOMPLETO"], default="EXCESO / REVISAR")
    d["_CONTROL"] = "OK"
    d.loc[d["_FECHA_DT"].isna(), "_CONTROL"] = "FECHA INVÁLIDA"
    d.loc[~d["_IDVAR_NORM"].isin(CANALES_ESPERADOS), "_CONTROL"] = "CANAL NO VÁLIDO"
    d.loc[d["_HORAS_VALIDAS"].eq(0), "_CONTROL"] = "SIN HORAS NUMÉRICAS"
    # Duplicados idénticos: una fila; duplicados conflictivos: excluir todas hasta validar.
    claves = ["_SERIAL_KEY", "_FECHA_DT", "_IDVAR_NORM"]
    for _, g in d[d["_CONTROL"].eq("OK")].groupby(claves, dropna=False):
        if len(g) > 1:
            if len(g[horas + ["_INTERVALOS"]].drop_duplicates()) == 1:
                d.loc[g.index[1:], "_CONTROL"] = "DUPLICADO IDÉNTICO"
            else:
                d.loc[g.index, "_CONTROL"] = "DUPLICADO CONFLICTIVO"
    validos = d[d["_CONTROL"].eq("OK")].copy()
    return validos, d

def construir_consumos_diarios(df, columnas, maestro):
    horas = columnas["horas"]
    base = df.copy()
    base["Energia_Diaria"] = base[horas].sum(axis=1, min_count=1)
    meta = maestro.set_index("_SERIAL_KEY")
    salida = pd.DataFrame({
        "Fecha": base["_FECHA_DT"], "SerialNo": base["_SERIAL_KEY"].map(meta["serial_medidor"]),
        "Nombre_Frontera": base["_SERIAL_KEY"].map(meta["nombre_frontera"]),
        "SIC": base["_SERIAL_KEY"].map(meta["SIC"]) if "SIC" in meta else "",
        "Canal": base["_IDVAR_NORM"], "Energia_Diaria": base["Energia_Diaria"],
        "Horas_Validas": base["_HORAS_VALIDAS"], "Intervalos": base["_INTERVALOS"],
        "Intervalos_Esperados": base["_INTERVALOS_ESPERADOS"], "Estado_Intervalos": base["_CONTROL_INTERVALOS"],
        "Horas_Negativas": base["_NEGATIVOS"]})
    salida["Estado_Consumo"] = np.select([salida["Horas_Negativas"].gt(0), salida["Horas_Validas"].lt(24), salida["Estado_Intervalos"].isin(["INCOMPLETO", "EXCESO / REVISAR"])], ["NEGATIVOS / REVISAR", "HORAS INCOMPLETAS", "INTERVALOS / REVISAR"], default="REGISTRADO")
    return salida.sort_values(["Fecha", "Nombre_Frontera", "SerialNo", "Canal"])
