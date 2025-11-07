# -*- coding: utf-8 -*-
import re
import os
from datetime import date
import speech_recognition as sr
from text_to_num import alpha2digit
from docx import Document
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.shared import Cm
# Conversión a PDF (Windows)
import win32com.client
import pythoncom

recognizer = sr.Recognizer()
saludo = "Hola, soy tu asistente virtual."

# Normalización del texto STT
def _prep_text_numbers(texto: str) -> str:
    # 1) Convierte números en palabras a dígitos (es-ES) con alpha2digit.
    # 2) Compacta espacios.
    # 3) Inserta espacio antes de 'm' si viene pegado ('2m' -> '2 m').
    try:
        texto = alpha2digit(texto, "es")
    except Exception:
        pass

    texto = re.sub(r'\s+', ' ', texto).strip()
    # '2m' / '2,5m' / '2.5m' -> '2 m'
    texto = re.sub(r'(\d(?:[.,]\d+)?)\s*(m\b)', r'\1 m', texto, flags=re.IGNORECASE)
    return texto

# Parsers específicos
def _extract_lengths_m(texto: str):
    # Extrae longitudes en metros:
    #   2 m / 2.0 m / 2,0 m / 2 metro / 2 metros
    # Devuelve lista[float]
    pat = r'\b(\d+(?:[.,]\d+)?)\s*(?:m|metro(?:s)?)\b'
    vals = [float(x.replace(',', '.')) for x in re.findall(pat, texto, flags=re.IGNORECASE)]
    return vals

def _parse_span_count(texto: str) -> int:
    # Detecta número declarado de tramos/vanos/paños/segmentos:
    #   '4 tramos', 'cuatro tramos' (ya convertido a '4 tramos'), etc.
    # Devuelve int (0 si no aparece)
    
    # ya viene con dígitos gracias a alpha2digit
    pat = r'\b(\d+)\s*(?:tramo(?:s)?|vano(?:s)?|paño(?:s)?|segmento(?:s)?)\b'
    m = re.search(pat, texto, flags=re.IGNORECASE)
    return int(m.group(1)) if m else 0

def _parse_q0(texto: str) -> float:
    # Detecta la carga distribuida (q0) con varios patrones:
    #   - "carga distribuida ... es de 400"
    #   - "carga ... es de 400"
    #   - "carga distribuida 400"
    #   - "carga 400 kg/m" / "400 kg/m"
    #   - "q0 400"
    # Usa el primer match encontrado. Devuelve float o 0.0 si no aparece.
    
    # 1) Frases muy típicas
    pats = [
        r'\bcarga\s+distribuida.*?(?:es\s+de|=)?\s*(\d+(?:[.,]\d+)?)\b',
        r'\bcarga\b.*?(?:distribuida)?\s*(?:es\s+de|=)?\s*(\d+(?:[.,]\d+)?)\b',
        r'\bq0\b\s*(\d+(?:[.,]\d+)?)\b',
        r'\b(\d+(?:[.,]\d+)?)\s*(?:kg/?m|k?N/?m|N/?m|t/?m)\b',  # número seguido de unidades
    ]
    for pat in pats:
        m = re.search(pat, texto, flags=re.IGNORECASE)
        if m:
            try:
                return float(m.group(1).replace(',', '.'))
            except Exception:
                pass

    # 2) Como último recurso: número cercano a la palabra 'carga' (ventana de 6-8 palabras)
    m = re.search(r'\bcarga(?:\s+\w+){0,8}?\s+(\d+(?:[.,]\d+)?)\b', texto, flags=re.IGNORECASE)
    if m:
        try:
            return float(m.group(1).replace(',', '.'))
        except Exception:
            pass

    return 0.0

def _parse_supports(texto: str) -> int:
    # Determina los apoyos:
    #   0 = todos articulados (default)
    #   1 = izquierdo empotrado
    #   2 = derecho empotrado
    #   3 = ambos empotrados
    t = texto

    if re.search(r'\b(ambos|en ambos extremos).*(empotrado|empotrados)\b', t, flags=re.IGNORECASE):
        return 3
    if re.search(r'\bizquierd[oa].*(empotrado|empotrada)\b', t, flags=re.IGNORECASE):
        return 1
    if re.search(r'\bderech[oa].*(empotrado|empotrada)\b', t, flags=re.IGNORECASE):
        return 2
    if re.search(r'\bapoyos?\s+fijos?\b', t, flags=re.IGNORECASE):
        return 0
    return 0

# Entrada de voz y parsing por fases
def obtener_instrucciones_por_voz(fase: int):
    if fase == 1:
        print(saludo)
        with sr.Microphone() as source:
            recognizer.adjust_for_ambient_noise(source)
            print("Escuchando...")
            try:
                audio = recognizer.listen(source, timeout=10, phrase_time_limit=20)
            except sr.WaitTimeoutError:
                print("Tiempo de espera agotado. No se detectó voz.")
                return 0, [], 0.0, 0

        try:
            texto_raw = recognizer.recognize_google(audio, language='es-ES').lower()
            print(f"Texto reconocido: {texto_raw}")

            # Normaliza con alpha2digit y prepara texto
            texto = _prep_text_numbers(texto_raw)
            # print(f"Texto normalizado: {texto}")

            # 1) Número declarado de tramos (si lo hay)
            declared_tramos = _parse_span_count(texto)

            # 2) Longitudes detectadas
            L_tramos = _extract_lengths_m(texto)
            n_l = len(L_tramos)

            # 3) Decide N_tramos
            if declared_tramos > 0:
                N_tramos = declared_tramos
                if declared_tramos > n_l:
                    # Relleno de longitudes faltantes:
                    default_len = L_tramos[-1] if n_l > 0 else 3.0
                    missing = declared_tramos - n_l
                    L_tramos.extend([default_len] * missing)
                    print(f"[Aviso] Declaraste {declared_tramos} tramos pero solo mencionaste {n_l} longitudes."
                          f" Se completan {missing} tramo(s) con {default_len} m por defecto.")
                elif declared_tramos < n_l:
                    # Más longitudes que tramos: ajusta N_tramos a longitudes dadas
                    print(f"[Aviso] Declaraste {declared_tramos} tramos pero mencionaste {n_l} longitudes."
                          f" Se usará N_tramos = {n_l} (tantas como longitudes).")
                    N_tramos = n_l
            else:
                # si no se declaró, usa la cantidad de longitudes encontradas
                N_tramos = n_l

            # 4) Carga distribuida
            q0 = _parse_q0(texto)

            # 5) Apoyos
            fixed = _parse_supports(texto)

            return N_tramos, L_tramos, q0, fixed

        except sr.UnknownValueError:
            print("Google Speech Recognition no pudo entender el audio.")
            return 0, [], 0.0, 0
        except sr.RequestError as e:
            print(f"No se pudo solicitar resultados de Google Speech Recognition; {e}")
            return 0, [], 0.0, 0

    elif fase == 2:
        # Inicializa por si hay timeout o errores
        R = ""
        M = ""
        V = ""
        d = ""
        docxword = ""
        end = ""
        with sr.Microphone() as source:
            recognizer.adjust_for_ambient_noise(source)
            print("Escuchando...")
            try:
                audio = recognizer.listen(source, timeout=5, phrase_time_limit=10)
            except sr.WaitTimeoutError:
                print("Tiempo de espera agotado. No se detectó voz.")
                return R, M, V, d, docxword, end

        try:
            texto_raw = recognizer.recognize_google(audio, language='es-ES').lower()
            print(f"Texto reconocido: {texto_raw}")

            t = texto_raw
            if "reacciones en los apoyos" in t:
                R = "muestrame las reacciones en los apoyos"
            if "diagrama de momentos flectores" in t:
                M = "muestrame el diagrama de momentos flectores"
            if "diagrama de fuerzas cortantes" in t:
                V = "muestrame el diagrama de fuerzas cortantes"
            if "deformada de la viga" in t:
                d = "muestrame la deformada de la viga"
            if "genera el reporte" in t:
                docxword = "genera el reporte"
            if "finaliza el programa" in t:
                end = "finaliza el programa"

            return R, M, V, d, docxword, end

        except sr.UnknownValueError:
            print("Google Speech Recognition no pudo entender el audio.")
            return R, M, V, d, docxword, end
        except sr.RequestError as e:
            print(f"No se pudo solicitar resultados de Google Speech Recognition; {e}")
            return R, M, V, d, docxword, end

# Generación de reporte
def generar_reporte(N_tramos, L_tramos, q0, fixed):
    document = Document()

    titulo = document.add_heading('ANÁLISIS ESTRUCTURAL DE VIGA PARAMÉTRICA MULTI PAÑOS', 0)
    titulo.alignment = WD_ALIGN_PARAGRAPH.CENTER

    try:
        font = document.styles['Normal'].font
        font.name = 'Century Gothic'
    except Exception:
        pass

    p = document.add_paragraph(
        "En este documento se muestra el análisis estructural de una viga continua paramétrica. "
    )
    p.add_run(
        "Se generará una determinada cantidad de tramos con las longitudes indicadas; además, "
        "podrá mostrar los diversos gráficos y diagramas."
    ).bold = True
    p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY

    document.add_heading("Datos de la Viga Continua", level=1)
    document.add_heading('Definición de la geometría', level=2)
    document.add_paragraph(f"La estructura consiste en {N_tramos} tramos.")
    for i, L in enumerate(L_tramos, 1):
        document.add_paragraph(f"El tramo {i} es de {L} m.")

    document.add_paragraph(f"Carga distribuida por tramo: {q0}")

    document.add_paragraph("Restricciones:")
    if fixed == 1:
        document.add_paragraph("Apoyo izquierdo empotrado; resto articulados.")
    elif fixed == 2:
        document.add_paragraph("Apoyo derecho empotrado; resto articulados.")
    elif fixed == 3:
        document.add_paragraph("Ambos apoyos empotrados.")
    else:
        document.add_paragraph("Apoyos articulados.")
    
    document.add_heading("Cargas Aplicadas", level=2)
    document.add_paragraph("Las cargas aplicadas a la estructura son:")
    document.add_picture("img\\2_loads.png", width=Cm(15))
    
    document.add_heading("Resultados", level=1)
    document.add_heading("Reacciones en los apoyos", level=2)
    document.add_picture("img\\3_ReactionForce.png", width=Cm(15))
    
    document.add_heading("Diagrama de Momentos Flectores", level=2)
    document.add_picture("img\\4_BendingMoment.png", width=Cm(15))
    
    document.add_heading("Diagrama de Fuerzas Cortantes", level=2)
    document.add_picture("img\\5_ShearForce.png", width=Cm(15))
    
    document.add_heading("Diagrama de Deformada de la viga", level=2)
    document.add_picture("img\\7_Displacement.png", width=Cm(15))
    
    str_today = str(date.today())
    name_doc = f"{str_today}_Reporte_AnalisisEstructural.docx"
    document.save(name_doc)
    print("Reporte DOCX generado exitosamente")

    # Exportar a PDF (Windows + Word)
    pythoncom.CoInitialize()
    try:
        wdFormatPDF = 17
        inputFile = os.path.abspath(name_doc)
        outputFile = os.path.abspath("Reporte_AnalisisEstructural.pdf")
        word = win32com.client.Dispatch('Word.Application')
        doc = word.Documents.Open(inputFile)
        doc.SaveAs(outputFile, FileFormat=wdFormatPDF)
        doc.Close()
        word.Quit()
        print("PDF generado exitosamente")
        os.startfile(outputFile)
    finally:
        pythoncom.CoUninitialize()
