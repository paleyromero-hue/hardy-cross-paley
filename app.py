import streamlit as st
import pandas as pd
import numpy as np

# Configuración de la página
st.set_page_config(page_title="Hardy Cross | Paley", layout="wide", page_icon="🏗️")

# --- 0. GESTIÓN DEL LOGOTIPO Y INICIO DE SESIÓN ---

def check_password():
    """Returns True if the user had correct password."""
    if "logged_in" not in st.session_state:
        st.session_state.logged_in = False

    if st.session_state.logged_in:
        return True

    # --- PANTALLA DE INICIO DE SESIÓN ---
    logo_file = "logo.png" # Cargar el logotipo que guardaste
    st.image(logo_file, width=200, output_format="PNG") # width ajustado

    st.title("🏗️ SOFWARE METODO DE CROOS")
    st.markdown("**Desarrollado por Paley Engineering**")
    st.markdown("**Version: 1.1**")

    # Formulario de contraseña
    st.markdown("---")
    st.header("Inicio de Sesión")
    password_input = st.text_input("Ingrese la contraseña para continuar:", type="password")

    # Contraseña de prueba (¡cambiar para producción!)
    VALID_PASSWORD = "romero" # RECUERDA CAMBIAR ESTO

    login_button = st.button("Ingresar", type="primary")

    if login_button:
        if password_input == VALID_PASSWORD:
            st.session_state.logged_in = True
            st.rerun() # Recargar para mostrar la app
        else:
            st.error("Contraseña incorrecta. Intente de nuevo.")

    return False

# --- MOSTRAR LA APLICACIÓN SÓLO SI ESTÁ REGISTRADO ---
if check_password():

    # --- INTEGRACIÓN DEL LOGOTIPO EN LA APP ---
    logo_file = "logo.png"

    # Logotipo en la barra lateral
    st.sidebar.image(logo_file, use_column_width=True, output_format="PNG")
    st.sidebar.markdown("---")
    st.sidebar.title("Hardy Cross | Paley")
    st.sidebar.markdown("**Paley Engineering**")

    # Logotipo en la parte superior de la app principal
    col_logo, col_title = st.columns([1, 4])
    with col_logo:
        st.image(logo_file, width=120, output_format="PNG")
    with col_title:
        st.title("🏗️ Método de Hardy Cross")
        st.markdown("**Desarrollado por Paley Engineering**")

    st.divider()

    # --- 1. CONFIGURACIÓN DE UNIDADES ---
    st.header("1. Configuración de Unidades")
    col1, col2, col3, col4 = st.columns(4)

    u_fuerza = col1.selectbox("Fuerza", ["kN", "ton", "kgf", "lb", "kip"])
    u_long = col2.selectbox("Longitud", ["m", "cm", "mm", "pies", "pulg"])
    u_momento = f"{u_fuerza}-{u_long}"

    # Generar opción derivada dinámicamente
    opciones_E = ["GPa", "MPa", "kgf/cm^2", "ksi", f"{u_fuerza}/{u_long}^2"]
    u_E = col3.selectbox("Módulo Elasticidad (E)", opciones_E)
    u_I = col4.selectbox("Inercia (I)", ["m^4", "cm^4", "mm^4", "pulg^4", "pies^4"])

    st.divider()

    # --- 2. DEFINICIÓN DE TRAMOS Y CARGAS ---
    st.header("2. Definición de Tramos y Cargas")
    num_tramos = st.number_input("¿Cuántos tramos tiene la estructura?", min_value=1, max_value=15, value=2)

    datos_tramos = []
    MEP = {}

    # Crear campos dinámicos según el número de tramos
    for i in range(int(num_tramos)):
        with st.expander(f"Configuración del Tramo {i+1}", expanded=True):
            c1, c2, c3, c4 = st.columns(4)
            nombre = c1.text_input(f"Nombre del tramo (ej. AB)", key=f"nom_{i}").strip().upper()
            L = c2.number_input(f"Longitud L ({u_long})", min_value=0.1, value=5.0, key=f"L_{i}")
            I = c3.number_input(f"Inercia I ({u_I})", min_value=0.0001, value=1.0, format="%.4f", key=f"I_{i}")
            articulado = c4.checkbox(f"¿Extremo exterior articulado?", key=f"art_{i}")
            f_ajuste = 0.75 if articulado else 1.0

            st.markdown("**Cargas en este tramo (Positivo = Hacia abajo):**")
            lc1, lc2, lc3 = st.columns(3)
            
            # Distribuida
            w = lc1.number_input(f"Carga Distribuida w ({u_fuerza}/{u_long})", value=0.0, key=f"w_{i}")
            
            # Puntual
            P = lc2.number_input(f"Carga Puntual P ({u_fuerza})", value=0.0, key=f"P_{i}")
            x = lc2.number_input(f"Dist. de carga P desde nodo izq. ({u_long})", min_value=0.0, max_value=float(L), value=L/2, key=f"x_{i}")
            
            # Asentamiento
            delta = lc3.number_input(f"Asentamiento Δ ({u_long})", value=0.0, key=f"del_{i}")
            val_E = lc3.number_input(f"Valor de E ({u_E}) para el cálculo", value=200.0, key=f"valE_{i}")
            hunde = lc3.selectbox("¿Qué apoyo se hunde?", ["Ninguno", "Izquierdo", "Derecho"], key=f"hun_{i}")

            # Cálculos internos si el nombre es válido (2 letras)
            if len(nombre) == 2:
                n1, n2 = nombre[0], nombre[1]
                e1, e2 = n1+n2, n2+n1
                m1, m2 = 0.0, 0.0

                # Calculo MEP Distribuida
                m1 += (w * L**2) / 12
                m2 -= (w * L**2) / 12

                # Calculo MEP Puntual
                if P != 0:
                    y = L - x
                    m1 += (P * x * y**2) / (L**2)
                    m2 -= (P * x**2 * y) / (L**2)

                # Calculo MEP Asentamiento
                if delta != 0 and hunde != "Ninguno":
                    momento_asentamiento = (6 * val_E * I * delta) / (L**2)
                    if hunde == "Izquierdo":
                        m1 -= momento_asentamiento
                        m2 -= momento_asentamiento
                    else:
                        m1 += momento_asentamiento
                        m2 += momento_asentamiento

                MEP[e1], MEP[e2] = m1, m2
                k_relativa = (I / L) * f_ajuste
                datos_tramos.append({'nombre': nombre, 'L': L, 'I': I, 'k': k_relativa})

    st.divider()

    # --- 3. CONFIGURACIÓN DE APOYOS ---
    st.header("3. Configuración de Apoyos")
    col_a, col_b = st.columns(2)
    emp = col_a.text_input("Nodos EMPOTRADOS (ej. A, E):").strip().upper()
    art = col_b.text_input("Nodos ARTICULADOS/SIMPLES (ej. C, D):").strip().upper()

    nodos_emp = [n.strip() for n in emp.split(',')] if emp else []
    nodos_art = [n.strip() for n in art.split(',')] if art else []

    # --- 4. MOTOR DE CÁLCULO ---
    st.divider()
    # st.write(MEP) # Para depurar

    if st.button("🚀 Calcular Momentos Finales (Hardy Cross)", type="primary", use_container_width=True):
        st.warning("⚠️ Asegúrese de que todas las unidades (L, Δ, E, I) sean consistentes antes de calcular asentamientos.")
        
        # Validaciones previas
        if len(datos_tramos) != num_tramos:
            st.error("Por favor, asegúrese de que todos los tramos tengan un nombre de 2 letras (ej. AB, BC).")
        else:
            # Preparación de datos
            extremos = []
            k_dict = {}
            mapa_nodos = {}
            mapa_transporte = {}

            for d in datos_tramos:
                e1, e2 = d['nombre'], d['nombre'][::-1]
                n1, n2 = e1[0], e1[1]
                extremos.extend([e1, e2])
                k_dict[e1] = k_dict[e2] = d['k']
                
                if n1 not in mapa_nodos: mapa_nodos[n1] = []
                if n2 not in mapa_nodos: mapa_nodos[n2] = []
                mapa_nodos[n1].append(e1)
                mapa_nodos[n2].append(e2)
                mapa_transporte[e1], mapa_transporte[e2] = e2, e1

            # Calculo de Factores de Distribución (FD)
            FD = {}
            for nodo, extrs in mapa_nodos.items():
                if nodo in nodos_emp:
                    for e in extrs: FD[e] = 0.0
                elif nodo in nodos_art:
                    for e in extrs: FD[e] = 1.0
                else:
                    suma_k = sum(k_dict[e] for e in extrs)
                    for e in extrs: FD[e] = k_dict[e] / suma_k

            # Iteraciones de Hardy Cross
            historial = [['FD'] + [FD[e] for e in extremos], ['MEP'] + [MEP[e] for e in extremos]]
            momentos_act = MEP.copy()
            tolerancia = 0.0001
            iterando = True
            paso = 1

            while iterando:
                # Balance
                balances = {}
                for nodo, extrs in mapa_nodos.items():
                    desequilibrio = sum(momentos_act[e] for e in extrs)
                    for e in extrs: balances[e] = -desequilibrio * FD[e]
                historial.append([f'Balance {paso}'] + [balances[e] for e in extremos])
                
                # Transporte
                transp = {e: 0.0 for e in extremos}
                for e in extremos:
                    transp[mapa_transporte[e]] = balances[e] * 0.5
                historial.append([f'Transp. {paso}'] + [transp[e] for e in extremos])
                
                momentos_act = transp.copy()
                if max([abs(v) for v in transp.values()]) < tolerancia or paso > 20:
                    iterando = False
                paso += 1

            # Construcción de la Tabla Final
            df = pd.DataFrame(historial, columns=['Paso'] + extremos)
            
            # Asegurar que la primera columna sea el índice para la suma matemática
            df_math = df.copy()
            df_math.set_index('Paso', inplace=True)
            m_finales = df_math.iloc[1:].sum() # Sumar desde MEP hacia abajo
            
            # Añadir fila de totales
            fila_final = ['M. FINAL'] + list(m_finales)
            df.loc[len(df)] = fila_final

            # Mostrar Resultados en Pantalla
            st.success("¡Cálculo completado con éxito!")
            st.subheader(f"Tabla de Iteraciones y Momentos Finales ({u_momento})")
            st.dataframe(df.style.format({col: "{:.4f}" for col in extremos}), use_container_width=True)
