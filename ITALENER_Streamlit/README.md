# TIC ENERGY | ITALENER Energy Analytics v1.0

Aplicación Streamlit para el CGM. No requiere instalar Python en los computadores de los operadores si se publica en un servicio de alojamiento.

## Publicación en Streamlit Community Cloud (una sola vez)

1. Confirma que TIC ENERGY autoriza almacenar/procesar los consumos en el proveedor de alojamiento. Community Cloud aloja sus aplicaciones en Estados Unidos. Si la política de la organización no lo permite, usa un alojamiento corporativo privado.
2. Crea un repositorio **privado** en https://github.com/new, por ejemplo `ticenergy-italener`. Sube el contenido de esta carpeta (no el ZIP), conservando la carpeta `.streamlit`. No subas volcados, reportes, contraseñas ni datos adicionales de clientes. Este proyecto incluye el maestro vigente de 74 medidores (nombres, seriales y metadatos, sin IP ni claves).
3. Ingresa a https://share.streamlit.io con la cuenta corporativa autorizada y conecta GitHub. Autoriza el acceso al repositorio privado.
4. Create app → Yup, I have an app. Selecciona el repositorio, rama `main` y archivo `app.py`. En App URL puedes escribir `ticenergy-italener` si está disponible. Selecciona Python 3.12 en Advanced settings si es necesario. Pulsa Deploy.
5. Verifica en Settings / Sharing que la aplicación es privada e invita exclusivamente los correos autorizados. No habilites acceso público.
6. Comparte la URL real que Streamlit genere. Los operadores abren el enlace, inician sesión si se solicita y cargan su volcado.

Guía oficial: https://docs.streamlit.io/deploy/streamlit-community-cloud/deploy-your-app/deploy
Privacidad e invitaciones: https://docs.streamlit.io/deploy/streamlit-community-cloud/share-your-app

**Disponibilidad:** Community Cloud es gratuito, pero suspende las apps después de 12 horas sin tráfico. Un usuario autorizado puede reactivarla con el botón de la página. Si el CGM requiere apertura inmediata 24/7, utiliza un servicio corporativo de alojamiento permanente con autenticación; el proyecto es portable. No se ha publicado ninguna URL desde esta entrega.

## Operación

- Maestro inicial: consolidado oficial × SIMEX, 03/12/2026 17:00, 74 medidores. Para actualizarlo, carga el nuevo consolidado `MEDIDORES SIMEX` o un CSV normalizado (mínimo `serial_medidor`, `nombre_frontera`; recomendable `TIPO`, `SIC`, `Integracion_min`, `CLASE FRONTERA`, `ESTADO INVENTARIO`). El maestro cargado se aplica al análisis de la sesión; para cambiar el predeterminado, reemplaza `maestro_italener.csv` en el repositorio.
- Carga el volcado CSV o XLSX con FECHA, SERIALNO, IDVAR, horas 0–23 e Intervalos si existe. Se admiten 366 días por análisis, máximo 50 MB de carga; para Excel con matriz larga, reduce el período si supera 1.048.575 registros por hoja. No se aplica nuevamente el factor externo (FM de cálculo = 1).
- Ajusta umbrales y pulsa **Analizar consumos**. Explora Dashboard, Inventario y faltantes, Consumos, Reactiva, Calidad y Exportar.
- Las sumas incluyen energía registrada parcial y negativos marcados, no energía estimada. El dashboard inicia con principales; los respaldos se pueden consultar aparte. La ausencia de datos queda vacía y no se confunde con cero. Los duplicados idénticos se cuentan una sola vez y los conflictivos se excluyen de las sumas, con trazabilidad. Intervalos desconocidos quedan por revisar. La cobertura se mide en canales-día y el período abarca la primera a la última fecha del archivo (incluye fechas intermedias faltantes).
- El criterio solar kWhD 18:00–06:00 es operativo; confirmar el sentido de medición por frontera. El excedente reactivo es diagnóstico, no liquidación tarifaria. Los TXT contienen seriales, uno por línea, no una instrucción de reporte automático.
- No hay base de datos histórica, integración directa con SIMEX o SharePoint, ni escritura en ellos. Los datos analizados quedan en memoria de la sesión, sin persistencia implementada por la app. Los operadores descargan el resultado antes de cerrar. El botón Limpiar sesión descarta resultados y Excel, no borra las selecciones de archivo del navegador.

## Desarrollo local (solo administrador, opcional)

```bash
python -m pip install -r requirements.txt
streamlit run app.py
```

## Validación de esta entrega

Motor probado con `volcado_170357.csv` real: 74 medidores, 50 con datos, 46 completos, 4 por revisar y 24 sin datos; período 1–2 diciembre 2026. Se verificó generación del libro Excel y escenario sin coincidencias (74 sin datos). Los módulos Python compilan. No se ejecutó la interfaz Streamlit en este entorno porque la dependencia no está instalada; falta verificar la interfaz en el alojamiento elegido. No se han subido archivos empresariales a un servicio externo.
