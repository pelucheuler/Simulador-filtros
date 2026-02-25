import streamlit as st
import pandas as pd
import plotly.graph_objects as go
from datetime import datetime
import time
import random

def app():
    st.set_page_config(page_title="SENA - Simulador Filtro de Mangas", layout="wide")
    
    st.markdown("""
    <style>
    .stApp { background-color: #f0f2f6; }
    </style>
    """, unsafe_allow_html=True)
    
    # --- VARIABLES DE ESTADO ---
    if 'nombre_aprendiz' not in st.session_state: st.session_state.nombre_aprendiz = ""
    if 'minuto_actual' not in st.session_state: st.session_state.minuto_actual = 0
    if 'turno_activo' not in st.session_state: st.session_state.turno_activo = False
    if 'esperando_respuesta' not in st.session_state: st.session_state.esperando_respuesta = False
    
    # Variables de proceso HMI
    if 'temp_filtro' not in st.session_state: st.session_state.temp_filtro = 75.0  # Límite 100°C
    if 'pm_cems' not in st.session_state: st.session_state.pm_cems = 60.0        # Límite 150 mg/m3
    if 'caudal_ventilador' not in st.session_state: st.session_state.caudal_ventilador = 100 # %
    
    # Variables de Evaluación
    if 'estado_planta' not in st.session_state: st.session_state.estado_planta = "🟢 OPERANDO NORMAL"
    if 'historial_decisiones' not in st.session_state: st.session_state.historial_decisiones = []

    st.title("🏭 Evaluador Individual: SCADA Filtro de Mangas")
    st.markdown("---")

    # ==========================================
    # PANTALLA DE INGRESO (REGISTRO)
    # ==========================================
    if not st.session_state.turno_activo and st.session_state.minuto_actual == 0:
        st.header("📝 Inicio de Turno - Operador de Cuarto de Control")
        st.info("""
        **MISIÓN DE 1 HORA (Simulada en Tiempo Real):**
        1. Mantén la Temperatura por debajo de **100 °C**.
        2. Mantén el Material Particulado (CEMS) por debajo de **150 mg/m³**.
        3. El sistema avanzará solo. Cuando ocurra un evento crítico, el sistema se pausará esperando tu orden.
        """)
        
        with st.form("registro_individual"):
            nombre = st.text_input("Nombre Completo del Aprendiz:")
            if st.form_submit_button("Asumir Turno de Control"):
                if nombre:
                    st.session_state.nombre_aprendiz = nombre
                    st.session_state.turno_activo = True
                    st.session_state.minuto_actual = 1
                    st.session_state.temp_filtro = 78.0
                    st.session_state.pm_cems = 65.0
                    st.rerun()
                else:
                    st.error("Por favor ingresa tu nombre para registrar la evaluación.")

    # ==========================================
    # ENTORNO SCADA ACTIVO (HMI CONTINUO)
    # ==========================================
    elif st.session_state.turno_activo:
        st.header(f"📟 HMI Filtro de Mangas | Operador: {st.session_state.nombre_aprendiz}")
        
        # CÁLCULO SEGURO PARA LA BARRA DE PROGRESO (Evita el error de > 1.0)
        progreso = min(1.0, st.session_state.minuto_actual / 60.0)
        minuto_mostrar = min(60, st.session_state.minuto_actual)
        st.progress(progreso, text=f"Minuto de Operación: {minuto_mostrar} de 60")
        
        # ALARMA GLOBAL SI HAY FALLA
        if st.session_state.estado_planta != "🟢 OPERANDO NORMAL":
            st.error(f"ESTADO DE PLANTA: {st.session_state.estado_planta}")
            st.warning("El turno ha sido abortado debido a violaciones de los límites operativos.")
        
        # PANEL DE INDICADORES (GAUGES)
        c1, c2, c3 = st.columns(3)
        
        with c1:
            fig_temp = go.Figure(go.Indicator(
                mode = "gauge+number", value = st.session_state.temp_filtro, title = {'text': "Temp. Filtro (°C)"},
                gauge = {'axis': {'range': [0, 150]},
                         'bar': {'color': "darkorange"},
                         'steps': [{'range': [0, 85], 'color': "lightgreen"},
                                   {'range': [85, 100], 'color': "yellow"},
                                   {'range': [100, 150], 'color': "red"}],
                         'threshold': {'line': {'color': "red", 'width': 4}, 'thickness': 0.75, 'value': 100}}
            ))
            fig_temp.update_layout(height=250, margin=dict(l=10, r=10, t=30, b=10))
            st.plotly_chart(fig_temp, use_container_width=True)

        with c2:
            fig_pm = go.Figure(go.Indicator(
                mode = "gauge+number", value = st.session_state.pm_cems, title = {'text': "CEMS - Material Particulado (mg/m³)"},
                gauge = {'axis': {'range': [0, 200]},
                         'bar': {'color': "purple"},
                         'steps': [{'range': [0, 100], 'color': "lightgreen"},
                                   {'range': [100, 150], 'color': "yellow"},
                                   {'range': [150, 200], 'color': "red"}],
                         'threshold': {'line': {'color': "red", 'width': 4}, 'thickness': 0.75, 'value': 150}}
            ))
            fig_pm.update_layout(height=250, margin=dict(l=10, r=10, t=30, b=10))
            st.plotly_chart(fig_pm, use_container_width=True)
            
        with c3:
            st.subheader("⚙️ Ventilador (Tiro Inducido)")
            st.metric("Caudal de Extracción", f"{st.session_state.caudal_ventilador}%")
        
        st.divider()

        # ==========================================
        # LÓGICA DE PAUSA ACTIVA (EVENTOS)
        # ==========================================
        minutos_criticos = [12, 24, 36, 48, 60]
        
        if st.session_state.estado_planta == "🟢 OPERANDO NORMAL" and st.session_state.minuto_actual <= 60:
            
            # Si llegamos a un minuto crítico, pausamos la simulación
            if st.session_state.minuto_actual in minutos_criticos and not st.session_state.esperando_respuesta:
                st.session_state.esperando_respuesta = True
                st.rerun()

            # SI ESTÁ EN PAUSA: Mostrar el formulario del evento
            if st.session_state.esperando_respuesta:
                st.error("⚠️ **¡ALERTA EN PLANTA! SIMULACIÓN PAUSADA ESPERANDO TU ORDEN**")
                
                with st.form(f"form_evento_{st.session_state.minuto_actual}"):
                    if st.session_state.minuto_actual == 12:
                        st.subheader("⚠️ Minuto 12: Aumento de Carga de Ceniza")
                        st.write("La caldera aumentó la producción. Entra más ceniza al filtro y el medidor CEMS sube lentamente.")
                        decision = st.radio("Acción en SCADA:", ["A. Aumentar caudal del ventilador al 120%.", "B. Aumentar frecuencia de limpieza por pulsos (Pulse-Jet).", "C. Apagar el sistema de limpieza."])
                        
                    elif st.session_state.minuto_actual == 24:
                        st.subheader("🔥 Minuto 24: Alerta de Chispas")
                        st.write("El sensor óptico en el ducto de entrada detecta chispas incandescentes viajando hacia el filtro de mangas.")
                        decision = st.radio("Acción de Emergencia:", ["A. Ignorar, las mangas resisten el fuego.", "B. Activar sistema de inyección de carbón activado.", "C. Abrir compuerta de derivación (Bypass) inmediatamente."])

                    elif st.session_state.minuto_actual == 36:
                        st.subheader("🌡️ Minuto 36: Pico de Temperatura")
                        st.write("Los gases de combustión están entrando muy calientes. La temperatura del filtro se acerca peligrosamente a 100°C.")
                        decision = st.radio("Acción Térmica:", ["A. Abrir la válvula de dilución de aire frío (Air Bleed).", "B. Reducir la limpieza por pulsos de aire.", "C. Inyectar agua directamente a las mangas."])

                    elif st.session_state.minuto_actual == 48:
                        st.subheader("💨 Minuto 48: Saturación y Caída de Presión")
                        st.write("La presión diferencial del filtro está alta. El CEMS marca tendencia al alza.")
                        decision = st.radio("Acción de Control Ambiental:", ["A. Reducir el caudal del ventilador al 70% para dar tiempo de filtrado.", "B. Aumentar el caudal del ventilador al máximo.", "C. Abrir compuertas de inspección para ventilar."])

                    elif st.session_state.minuto_actual == 60:
                        st.subheader("✅ Minuto 60: Fin de Turno - Inspección")
                        st.write("Turno finalizado. Debes dejar un reporte para el siguiente turno sobre el estado de las mangas.")
                        decision = st.radio("Reporte Final:", ["A. Recomendar lavado con agua a presión.", "B. Recomendar inspección con luz ultravioleta (Polvo fluorescente) para micro-fugas.", "C. Indicar que las mangas durarán 10 años más."])

                    if st.form_submit_button("Ejecutar Acción"):
                        resultado = ""; temp_cambio = 0; pm_cambio = 0
                        
                        # Evaluación (Misma lógica que definimos antes)
                        if st.session_state.minuto_actual == 12:
                            if "B." in decision: resultado = "Correcto. Pulsos estabilizan el PM."; pm_cambio = -15; temp_cambio = 1
                            elif "A." in decision: resultado = "Incorrecto. Más caudal arrastra ceniza."; pm_cambio = 40; temp_cambio = 5
                            else: resultado = "Pésimo. Taponaste el filtro."; pm_cambio = 80; temp_cambio = 10
                                
                        elif st.session_state.minuto_actual == 24:
                            if "C." in decision: resultado = "Correcto. Bypass desvió la chispa."; pm_cambio = 10; temp_cambio = -5
                            else: resultado = "¡CATASTROFE! Chispas quemaron mangas."; temp_cambio = 50; pm_cambio = 150
                                
                        elif st.session_state.minuto_actual == 36:
                            if "A." in decision: resultado = "Correcto. Aire frío bajó la temperatura."; temp_cambio = -15; pm_cambio = 5
                            elif "C." in decision: resultado = "Error gravísimo. El agua formó lodo."; temp_cambio = -20; pm_cambio = 90
                            else: resultado = "Incorrecto. Temperatura siguió subiendo."; temp_cambio = 15; pm_cambio = 10
                                
                        elif st.session_state.minuto_actual == 48:
                            if "A." in decision: resultado = "Correcto. Menos presión mejora filtrado."; st.session_state.caudal_ventilador = 70; pm_cambio = -30; temp_cambio = 2
                            else: resultado = "Error. Forzar caudal rompió mangas."; pm_cambio = 100; temp_cambio = 5
                                
                        elif st.session_state.minuto_actual == 60:
                            if "B." in decision: resultado = "Excelente. Luz UV halla micro-fugas."; pm_cambio = -10; temp_cambio = -5
                            else: resultado = "Mal reporte. Mangas no se lavan con agua."; pm_cambio = 20; temp_cambio = 0

                        # Aplicar impactos
                        st.session_state.temp_filtro += temp_cambio
                        st.session_state.pm_cems += pm_cambio
                        st.session_state.historial_decisiones.append(f"Min {st.session_state.minuto_actual} | Decisión: {decision[:15]}... | Result: {resultado}")
                        
                        # Verificar si superó los límites críticos
                        if st.session_state.temp_filtro >= 100:
                            st.session_state.estado_planta = "🔥 MANGAS INCENDIADAS (Temp > 100°C)"
                        elif st.session_state.pm_cems >= 150:
                            st.session_state.estado_planta = "🛑 MULTA AMBIENTAL POR CEMS (PM > 150 mg/m³)"
                        
                        # Quitar pausa, avanzar 1 minuto y continuar el ciclo
                        st.session_state.esperando_respuesta = False
                        st.session_state.minuto_actual += 1
                        st.rerun()

            # SI NO ESTÁ EN PAUSA: Ejecutar el motor de tiempo continuo
            else:
                # Añadir ruido aleatorio para que los medidores se vean "vivos"
                st.session_state.temp_filtro += random.uniform(-0.2, 0.4)
                st.session_state.pm_cems += random.uniform(-0.5, 0.8)
                
                # Verificar fallas accidentales por acumulación térmica
                if st.session_state.temp_filtro >= 100:
                    st.session_state.estado_planta = "🔥 MANGAS INCENDIADAS (Temp > 100°C)"
                elif st.session_state.pm_cems >= 150:
                    st.session_state.estado_planta = "🛑 MULTA AMBIENTAL POR CEMS (PM > 150 mg/m³)"
                
                # Avanzar reloj 1 minuto y esperar 1 segundo real
                st.session_state.minuto_actual += 1
                time.sleep(1.0)
                st.rerun()

    # ==========================================
    # PANTALLA DE RESULTADO Y DESCARGA
    # ==========================================
    if st.session_state.turno_activo and (st.session_state.estado_planta != "🟢 OPERANDO NORMAL" or st.session_state.minuto_actual > 60):
        
        st.header("📄 Reporte de Turno Individual")
        
        if st.session_state.estado_planta == "🟢 OPERANDO NORMAL":
            st.success("🏆 ¡Turno Completado con Éxito! Mantuviste la temperatura segura y cumpliste la normativa ambiental.")
            nota = "Aprobado"
        else:
            st.error(f"❌ Turno Abortado. Causa: {st.session_state.estado_planta}")
            nota = "Reprobado"
            
        c_r1, c_r2 = st.columns(2)
        c_r1.metric("Temperatura Final (°C)", f"{st.session_state.temp_filtro:.1f}°C")
        c_r2.metric("Lectura CEMS Final (mg/m³)", f"{st.session_state.pm_cems:.1f} mg/m³")
        
        st.subheader("Bitácora de Decisiones:")
        for log in st.session_state.historial_decisiones:
            st.write(f"- {log}")
            
        if st.button("Finalizar y Guardar Reporte"):
            df_reporte = pd.DataFrame([{
                "Nombre Aprendiz": st.session_state.nombre_aprendiz,
                "Estado Final": st.session_state.estado_planta,
                "Evaluación": nota,
                "Temp Max (°C)": round(st.session_state.temp_filtro, 1),
                "CEMS Max (mg/m3)": round(st.session_state.pm_cems, 1),
                "Bitácora": " || ".join(st.session_state.historial_decisiones),
                "Fecha": datetime.now().strftime("%Y-%m-%d %H:%M")
            }])
            
            csv = df_reporte.to_csv(index=False).encode('utf-8')
            st.download_button(
                label="📥 Descargar Reporte Individual (CSV)",
                data=csv,
                file_name=f"Evaluacion_Filtros_{st.session_state.nombre_aprendiz.replace(' ', '_')}.csv",
                mime='text/csv'
            )
            
            if st.button("Reiniciar Simulador para otro Aprendiz"):
                for key in list(st.session_state.keys()):
                    del st.session_state[key]
                st.rerun()

if __name__ == "__main__":
    app()