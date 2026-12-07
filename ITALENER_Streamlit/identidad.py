"""Identidad visual TIC ENERGY: manual corporativo, pp. 6, 11, 20–22."""
import streamlit as st

VERDE = '#00AC0F'
OSCURO = '#163A1A'
ACENTO = '#FF8C00'
GRIS = '#3C3F3C'
NEUTRO = '#DBE0DA'
ESTADOS = {'COMPLETO': VERDE, 'POR REVISAR': ACENTO, 'SIN DATOS': '#C43D3D'}
PALETA = [VERDE, OSCURO, ACENTO, '#79C94B', '#3C3F3C']
LOGO = 'data:image/png;base64,iVBORw0KGgoAAAANSUhEUgAAAPAAAABGAgMAAACPqPFpAAAADFBMVEX///////7R8NMIrROXehIGAAAFVUlEQVR42u2XX2wUVRTGf3d2dqsVkoFOMYIREgxGCG1DSFReOg2gD0gY6A5ClOiTRtTUB3wzWgiaaCAQow9oTEyABHYWuyYaNYI7VYk8kFCRPwkaA7SmyhZ2FNCls7PHh5l2p8UHuzz4oCfZbHIz3/3Od+4595wL/z1TY/9ZcBvdJBv/GrG0ciWnrMbAdo+I/GJOEZWKFP90FJhW4XwDxHqPHOzaLBWjEa/XyS8Y9NRWNHJeq2pdTpejFS80Euv2IRMw2ysNxNuUrRagHq41ILqlZoIJZnH71MGrYnfT7VMXrdovgLoXWHV9SqI1QLf3gunYcCw1tfQApHMdlL7+BrTMQFRggNtqEXyUhSAteSdIgyiQfKtFcNRyVTYoAMwMbdTC2j7Qi3Z9XyvaepJEK7Gso7KqmnZGZqsulaV3llOauQGAZ87lGO7dA6OZ2p5nRzNQ06C28a4cw3t6n/79wHAPAB+AockKHWYDa0RERLYXRSrrRKQi4VqpiEi1KCLZokilU+zH5QI6mX0Ucrx7kuOrN1LVGd6pALRTzYq2ochXr+53mwUZn6XfMojOSgcHHlgy8tLrHwKc3OlAZln/9IsOfwzdJHotoHzUKTw0PskD3Ln8MdkCcKmDw27ftfIRTriu0RFHqQ42AEawbDxA5zkRqZnmDBGRg3TdY8AaQ3vLgke2iUhFZGtd86CIyB1yoVMMNKrO+8+DOrJ4GXDwU6e4+Iqxqm9u+EJRKkDgHoooxc0jeSDwmIb0SuRUD8+JXOtqFzmg3bDQ3Nfa9rXlcrncZ49skwpK5DupSBWKYZMMyvl2mSl+MbTQgAHnnUU0f7+b/RuzAtoGaptq6+8/s36rCcqxI6HKyUbJl7aAtBWABinrC+fMHPWKtX9T92EgzKKyyjFbP+8cASl5cZRKBSgAVY8U6bHCALd1wRx9/6buvAByGBmRKuVUvzmQqIDxgAeueGlueGNpWjq9aLPqzk9M45cf2GWC8iOwMgAbYNZ6HfDHmKF02unO11tXZGdz0PTlQATW+n6Moi0eYe8YOPQA/Gz+pmxq3ji5+vfho+Vyhg9XY+algKy0bwJf705cGXE//BjlOABetOxbwPRk9k9uwAkbQEDmwfHEnootgKomPwzijl2pL92IKKqIlwCnAVgaJvmbD0b+Sf3AmnonXoAy71FgKasB008y/7ze4oZ6MWqloZoHENXZMWodEXO1FdAxgGsT9N1+m49y7IhZOTaS526kACnCsThOA3UeA9S8wWS4umwLKXnRTSKlAvIEQC9AEIOPNVkATRYMJCVL0QfVasXMrXZUGLoFIZfjgKXSBikbHVK9OxLgJg8QtxBxiZuPCiPw4MHx47/S74EFMKMzKbl0QIcmGQIfSEl8YnMHAK7GYNW/BTyAcLQj4fWZp6oALRF4QgswKcTgamE1oUcVHgrrOVM1Wm0zDkHH5MwbGHdb7p5v4QNqaMQDMCxEZzHq47iep03ECgY7xo7qWPMpoErL7r2RWA91SOaX+p6M79yRJBBYbsl4vSj1AhD2t3XuAEi9epwl4cUfRN5kEnOVmgejviXWWBB+s/a/7eO3XB7t8IAr7p/Fh93Hbv+As30ujGZGv3JHM1D76pK4w2/s5qy34Fc/OUqtKf+s4lFKoWNg2fB38+SEFgtIk9p7H8FCa2UkywkK1x037VDyHAjSwUfZqLnLoWzptENQcCSfHB/fK59rcHxUGRkun4imsUZG5sHyrimPzOPD+vLytikP6/E1FHSfQGvxGn2orCuvbPyZM6M89VCP355XhcbBjVgd7N0KOPBvAVz8156kWf63f2B/AdfUOBvrld+zAAAAAElFTkSuQmCC'

def aplicar_identidad():
    st.markdown("""
    <style>
    @import url('https://fonts.googleapis.com/css2?family=Archivo:wght@400;500;600;700&family=Saira:wght@400;500;600;700&display=swap');
    :root { --tic-green:#00AC0F; --tic-dark:#163A1A; --tic-gray:#3C3F3C; --tic-line:#DBE0DA; }
    .stApp { background:#F5F7F4; }
    [data-testid="stAppViewContainer"] .block-container {
        max-width:1560px; padding-top:2.2rem; padding-bottom:3rem;
        padding-left:clamp(1rem,3vw,3rem); padding-right:clamp(1rem,3vw,3rem);
    }
    .stApp, .stMarkdown p, [data-testid="stWidgetLabel"], [data-testid="stMetricLabel"] {font-family:Archivo,Arial,sans-serif;}
    h1,h2,h3,h4,[data-testid="stMetricValue"] {font-family:Saira,Arial,sans-serif !important;}
    h1,h2,h3 {color:var(--tic-dark); letter-spacing:-.025em;}
    [data-testid="stSidebar"] {background:#FFFFFF; border-right:1px solid var(--tic-line);}
    [data-testid="stSidebar"] [data-testid="stRadio"] label {padding:.25rem .35rem; border-radius:8px;}
    [data-testid="stSidebar"] [data-testid="stRadio"] label:hover {background:#EAF5E9;}
    [data-testid="stMetric"] {background:white;border:1px solid #E3E9E1;border-top:3px solid var(--tic-green);padding:1rem;border-radius:12px;min-height:100px;box-shadow:0 2px 8px #163a1a08;}
    [data-testid="stMetricValue"] {color:var(--tic-dark);font-variant-numeric:tabular-nums;font-weight:600;font-size:clamp(1.1rem,2vw,1.85rem);}
    [data-testid="stMetricLabel"] {color:#3C3F3C;}
    [data-testid="stButton"] button,[data-testid="stDownloadButton"] button,[data-testid="stFormSubmitButton"] button {border-radius:9px; font-weight:600;transition:background-color .15s,border-color .15s;}
    button[kind="primary"],button[data-testid="stBaseButton-primary"],button[data-testid="stBaseButton-primaryFormSubmit"] {background:#163A1A;color:white;border-color:#163A1A;}
    button[kind="primary"]:hover,button[data-testid="stBaseButton-primary"]:hover {background:#24572a;color:white;}
    [data-testid="stPlotlyChart"] {background:white;border:1px solid #E3E9E1;border-radius:12px;padding:.3rem;overflow:hidden;}
    [data-testid="stDataFrame"],[data-testid="stFileUploaderDropzone"] {border-radius:10px;}
    [data-testid="stExpander"] {background:white;border-radius:10px;}
    .tic-hero {display:flex;align-items:center;justify-content:space-between;gap:1rem;background:#fff;border:1px solid #DBE0DA;border-left:5px solid #00AC0F;border-radius:14px;padding:1.1rem 1.4rem;margin:0 0 1.25rem;}
    .tic-hero h1 {margin:0;padding:0;font:600 clamp(1.45rem,3vw,2.25rem)/1.2 Saira,Arial,sans-serif;color:#163A1A;}
    .tic-hero p {margin:.35rem 0 0;color:#3C3F3C;font-size:.9rem;}
    .tic-kicker {font:600 .72rem Archivo,Arial,sans-serif;letter-spacing:.12em;color:#38743E;text-transform:uppercase;margin-bottom:.35rem;}
    .tic-version {white-space:nowrap;align-self:flex-start;background:#EAF5E9;border:1px solid #DBE0DA;border-radius:100px;padding:.4rem .75rem;color:#163A1A;font:600 .76rem Archivo,Arial,sans-serif;}
    .tic-logo {display:block;width:220px;max-width:100%;height:auto;margin:.25rem auto .8rem;}
    @media(max-width:700px){.tic-hero{padding:1rem;flex-wrap:wrap}.tic-version{align-self:auto}.block-container{padding-top:1.5rem!important;}}
    @media(prefers-reduced-motion:reduce){.stApp *{transition:none!important;}}
    </style>
    """, unsafe_allow_html=True)

def logo_sidebar():
    st.markdown(f'<img class="tic-logo" src="{LOGO}" alt="TIC ENERGY">', unsafe_allow_html=True)

def cabecera():
    st.markdown('''<div class="tic-hero"><div><div class="tic-kicker">Centro de Gestión de Medida · CGM</div><h1>ITALENER | Energy Analytics</h1><p>Monitoreo de medición, consumos y calidad de datos.</p></div><span class="tic-version">V2.2 · CGM</span></div>''', unsafe_allow_html=True)

def grafica(fig, **kwargs):
    fig.update_layout(template='plotly_white',paper_bgcolor='#FFFFFF',plot_bgcolor='#FFFFFF',
                      font=dict(family='Archivo, Arial, sans-serif',color=GRIS,size=12),
                      title_font=dict(family='Saira, Arial, sans-serif',color=OSCURO,size=17),
                      colorway=PALETA,margin=dict(l=35,r=20,t=55,b=35),
                      hoverlabel=dict(bgcolor='white',font_color=GRIS),
                      legend_title_text='')
    fig.update_xaxes(gridcolor='#EDF1EC',zerolinecolor='#DBE0DA')
    fig.update_yaxes(gridcolor='#EDF1EC',zerolinecolor='#DBE0DA')
    kwargs.pop('theme',None)
    st.plotly_chart(fig,theme=None,config={'displaylogo':False,'responsive':True,'scrollZoom':False},**kwargs)
