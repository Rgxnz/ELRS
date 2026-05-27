# app_frontend.py
import streamlit as st
from dotenv import load_dotenv
load_dotenv() # Cargar variables de entorno

import sys
import os
import time
import uuid 
from io import StringIO, BytesIO
import pypdf
import docx # Requiere: pip install python-docx
from PIL import Image
import pandas as pd
import json

# Aseguramos path para importar módulos locales
sys.path.append(os.path.dirname(os.path.abspath(__file__)))
from gemini_adapter import GeminiAdapter
from elrs_core.github_client import GitHubClient
from elrs_core.constants import SUPPORTED_EXTENSIONS

# --- CONFIGURACIÓN DE PÁGINA ---
st.set_page_config(
    page_title="ELRS AI - Code Architect", 
    page_icon="🧠", 
    layout="wide",
    initial_sidebar_state="expanded"
)

# --- CSS: ESTILO DARK MODE PROFESIONAL ---
st.markdown("""
<style>
    /* 1. FONDO GENERAL */
    .stApp { background-color: #0E1117; color: #E3E3E3; }

    /* 2. SIDEBAR */
    section[data-testid="stSidebar"] {
        background-color: #161B22;
        border-right: 1px solid #30363D;
    }

    /* 3. INPUTS DE TEXTO */
    .stTextInput input {
        background-color: #0D1117;
        border: 1px solid #30363D;
        color: #C9D1D9;
        border-radius: 6px;
    }

    /* 4. MENSAJES DE CHAT */
    .stChatMessage {
        background-color: #161B22;
        border: 1px solid #30363D;
        border-radius: 10px;
        padding: 15px;
        margin-bottom: 10px;
    }

    /* 5. METRICAS DE ELRS */
    div[data-testid="stMetricValue"] {
        font-size: 1.2rem !important;
        color: #58A6FF !important;
    }

    /* 6. EXPANDERS */
    .streamlit-expanderHeader {
        background-color: #21262D;
        border-radius: 6px;
    }

    /* NEW: Contenedores de contenido dentro de un mensaje (cards) */
    .elrs-content-card {
        background-color: #0D1117; /* Un poco más oscuro que el fondo del mensaje */
        border: 1px solid #30363D;
        border-radius: 8px;
        padding: 10px;
        margin-bottom: 8px; /* Espacio entre cards */
        margin-top: 8px; /* Espacio antes de la primera card */
    }
    /* Ajustes para bloques de código dentro de las cards */
    .elrs-content-card .stCodeBlock { /* Streamlit envuelve el código en un div con esta clase */
        background-color: transparent; /* Usar el fondo de la card */
        border: none;
        padding: 0; /* Eliminar padding extra del bloque de código */
        margin: 0; /* Eliminar margen extra del bloque de código */
    }
    .elrs-content-card pre {
        background-color: transparent; /* Asegurar que el pre dentro del code block también sea transparente */
        margin: 0;
        padding: 0;
        border: none;
    }
</style>
""", unsafe_allow_html=True)

# --- INICIALIZACIÓN DE ESTADO ---
if "messages" not in st.session_state:
    st.session_state.messages = []
if "session_id" not in st.session_state:
    st.session_state.session_id = str(uuid.uuid4())
if "repo_context" not in st.session_state:
    st.session_state.repo_context = None 
if "repo_metadata" not in st.session_state:
    st.session_state.repo_metadata = None
if "repo_url" not in st.session_state:
    st.session_state.repo_url = None

# Instancia del adaptador
adapter = GeminiAdapter()

# --- FUNCIONES AUXILIARES ---

def read_file_content(uploaded_file) -> str:
    """
    Lee el contenido de un archivo subido dependiendo de su extensión.
    Soporta: PDF, DOCX, TXT, PY, MD, JSON, etc.
    """
    try:
        # 1. Archivos PDF
        if uploaded_file.name.lower().endswith(".pdf"):
            reader = pypdf.PdfReader(uploaded_file)
            text = ""
            for page in reader.pages:
                extracted = page.extract_text()
                if extracted:
                    text += extracted + "\n"
            return text if text.strip() else "[PDF sin texto seleccionable (posible imagen scan)]"

        # 2. Archivos Word (.docx)
        elif uploaded_file.name.lower().endswith(".docx"):
            doc = docx.Document(uploaded_file)
            full_text = []
            for para in doc.paragraphs:
                full_text.append(para.text)
            return "\n".join(full_text)

        # 3. Archivos de Texto / Código
        else:
            # Intentamos decodificar como utf-8
            return uploaded_file.getvalue().decode("utf-8", errors='ignore')

    except Exception as e:
        return f"[Error leyendo archivo {uploaded_file.name}: {str(e)}]"

def process_github_repo(url):
    """Descarga y procesa el repositorio usando GitHubClient."""
    client = GitHubClient()
    owner_repo = client.extract_owner_repo_from_url(url)

    if not owner_repo:
        st.sidebar.error("❌ URL de GitHub no válida.")
        return False

    owner, repo = owner_repo
    with st.sidebar.status(f"🔄 Analizando {owner}/{repo}...") as status:
        status.write("Obteniendo metadatos...")
        meta = client.get_repo_info(owner, repo)

        status.write("Escaneando archivos...")
        # Guardamos en sesión para que el Adapter lo use
        st.session_state.repo_metadata = meta
        st.session_state.repo_url = url
        st.session_state.repo_context = {"source": "github_url", "url": url}

        status.update(label="✅ Repositorio Conectado", state="complete")
        return True

def render_elrs_metrics(metadata):
    """Visualiza los metadatos epistémicos en el chat."""
    cols = st.columns(4)
    conf = metadata.get('confidence', 0.0)
    status = metadata.get('status', 'Unknown')

    # Color dinámico según confianza
    color = "red"
    if conf > 0.8: color = "green"
    elif conf > 0.5: color = "orange"

    cols[0].markdown(f"**Confianza:** :{color}[{conf:.0%}]")
    cols[1].markdown(f"**Estatus:** `{status}`")

    gaps = metadata.get('gaps', [])
    if gaps:
        with st.expander(f"⚠️ {len(gaps)} Brechas Detectadas", expanded=False):
            for gap in gaps:
                st.caption(f"• {gap}")

    doc = metadata.get('technical_documentation')
    if doc:
        with st.expander("📘 Documentación Técnica Generada", expanded=False):
            st.markdown(doc)

# --- NUEVA FUNCIÓN: GENERAR CONTENIDO DE CONVERSACIÓN PARA DESCARGA ---
def generate_conversation_download_content(format_type: str = "markdown") -> str:
    """
    Genera el contenido de la conversación en el formato especificado.
    """
    conversation_lines = []
    if format_type == "markdown":
        for msg in st.session_state.messages:
            role = "🧑‍💻 Usuario" if msg["role"] == "user" else "🧠 ELRS AI"
            conversation_lines.append(f"## {role}:\n")
            conversation_lines.append(msg["content"])
            if "metadata" in msg and msg["role"] == "assistant":
                meta = msg["metadata"]
                conversation_lines.append(f"\n**Metadatos ELRS:**")
                conversation_lines.append(f"- Confianza: {meta.get('confidence', 0.0):.0%}")
                conversation_lines.append(f"- Estatus: {meta.get('status', 'Unknown')}")
                if meta.get('gaps'):
                    conversation_lines.append("- Brechas: " + "; ".join(meta['gaps']))
                if meta.get('technical_documentation'):
                    conversation_lines.append(f"\n**Documentación Técnica:**\n{meta['technical_documentation']}")
                conversation_lines.append("\n---\n")
        return "\n".join(conversation_lines)
    elif format_type == "json":
        # Convertir mensajes a un formato JSON serializable, manejando objetos Part de Gemini si existen
        serializable_messages = []
        for msg in st.session_state.messages:
            serializable_msg = {
                "role": msg["role"],
                "content": str(msg["content"]) # Asegurar que el contenido sea string
            }
            if "metadata" in msg:
                serializable_msg["metadata"] = msg["metadata"]
            serializable_messages.append(serializable_msg)
        return json.dumps(serializable_messages, indent=2, ensure_ascii=False)
    else: # Default a texto plano
        for msg in st.session_state.messages:
            role = "Usuario" if msg["role"] == "user" else "ELRS AI"
            conversation_lines.append(f"{role}:\n{msg['content']}\n")
            if "metadata" in msg and msg["role"] == "assistant":
                meta = msg["metadata"]
                conversation_lines.append(f"  Confianza: {meta.get('confidence', 0.0):.0%}, Estatus: {meta.get('status', 'Unknown')}")
                if meta.get('gaps'):
                    conversation_lines.append("  Brechas: " + "; ".join(meta['gaps']))
            conversation_lines.append("-" * 30 + "\n")
        return "\n".join(conversation_lines)

# --- FUNCIÓN MODIFICADA: DIVIDIR Y MOSTRAR CONTENIDO (TEXTO Y CÓDIGO) EN CARDS ---
def display_content_with_code_blocks(content: str):
    """
    Divide el contenido en bloques de texto y código, y los renderiza por separado
    dentro de "cards" individuales, aplicando un estilo personalizado.
    """
    parts = content.split('```')
    is_code_block = False
    
    for i, part in enumerate(parts):
        if i == 0 and not part.strip():
            is_code_block = True
            continue

        # Solo renderizar si hay contenido real en la parte
        if part.strip():
            # Abre la card personalizada
            st.markdown('<div class="elrs-content-card">', unsafe_allow_html=True) 
            if is_code_block:
                # Es un bloque de código. Extraer el lenguaje si está presente.
                lines = part.strip().split('\n', 1)
                if len(lines) > 1 and lines[0] and not lines[0].isspace():
                    lang = lines[0].strip()
                    code = lines[1].strip()
                else:
                    lang = "text" # o "python", "js", etc. si se puede inferir
                    code = part.strip()
                st.code(code, language=lang)
            else:
                # Es un bloque de texto Markdown.
                st.markdown(part.strip())
            # Cierra la card personalizada
            st.markdown('</div>', unsafe_allow_html=True) 
        
        is_code_block = not is_code_block # Alternar estado para el siguiente bloque

# --- SIDEBAR: CONTEXTO Y CONFIGURACIÓN ---
with st.sidebar:
    st.header("🧠 ELRS Context Manager")

    # 1. GITHUB INTEGRATION
    st.subheader("🔗 Repositorio")
    repo_url_input = st.text_input("URL de GitHub", placeholder="https://github.com/usuario/repo")
    if st.button("Analizar Repo") and repo_url_input:
        process_github_repo(repo_url_input)

    if st.session_state.repo_metadata:
        m = st.session_state.repo_metadata
        st.success(f"Conectado: **{m.get('name')}**")
        st.caption(f"⭐ {m.get('stargazers_count')} | 🍴 {m.get('forks_count')}")
        st.caption(f"📝 {m.get('description')}")

    # 2. FILE UPLOAD
    st.subheader("📂 Archivos Locales")

    # Lista explícita de extensiones permitidas incluyendo DOCX
    allowed_types = ["txt", "pdf", "docx", "py", "md", "json", "js", "html", "css", "csv"]

    uploaded_files = st.file_uploader(
        "Sube código o documentos", 
        type=allowed_types, 
        accept_multiple_files=True,
        help="Sube archivos de texto, código, PDF o Word (.docx)"
    )

    # --- NUEVA SECCIÓN: GESTIÓN DE CONVERSACIÓN ---
    st.subheader("💬 Conversación")

    # Botón para limpiar conversación
    if st.button("🗑️ Limpiar Conversación"):
        st.session_state.messages = []
        st.session_state.repo_context = None
        st.session_state.repo_metadata = None
        st.session_state.repo_url = None
        st.rerun()

    # Selector de formato y botón de descarga
    if st.session_state.messages: # Solo mostrar si hay mensajes
        download_format = st.selectbox(
            "Formato de descarga:",
            ("Markdown (.md)", "JSON (.json)", "Texto Plano (.txt)")
        )

        # Generar contenido y nombre del archivo dinámicamente
        if "Markdown" in download_format:
            download_content = generate_conversation_download_content("markdown")
            filename = f"conversacion_elrs_{st.session_state.session_id}.md"
            mime_type = "text/markdown"
        elif "JSON" in download_format:
            download_content = generate_conversation_download_content("json")
            filename = f"conversacion_elrs_{st.session_state.session_id}.json"
            mime_type = "application/json"
        else: # Texto Plano
            download_content = generate_conversation_download_content("plain")
            filename = f"conversacion_elrs_{st.session_state.session_id}.txt"
            mime_type = "text/plain"

        st.download_button(
            label="⬇️ Descargar Conversación",
            data=download_content.encode("utf-8"),
            file_name=filename,
            mime=mime_type,
            help="Descarga el historial completo de la conversación."
        )

# --- INTERFAZ PRINCIPAL DE CHAT ---
st.title("ELRS: Arquitecto de Código Epistémico")
st.markdown("Sistema de razonamiento con calibración de confianza y análisis de repositorios.")

# 1. Mostrar historial
for msg in st.session_state.messages:
    with st.chat_message(msg["role"]):
        # Usamos la nueva función para renderizar el contenido
        display_content_with_code_blocks(msg["content"])
        if "metadata" in msg:
            render_elrs_metrics(msg["metadata"])

# 2. Input de Usuario
if prompt := st.chat_input("Consulta sobre el código o documentación..."):
    # Agregar mensaje de usuario
    st.session_state.messages.append({"role": "user", "content": prompt})
    with st.chat_message("user"):
        st.markdown(prompt)

    # 3. Generar Respuesta
    with st.chat_message("assistant"):
        with st.spinner("🔍 ELRS analizando estructura epistémica y código..."):
            try:
                # Preparamos el contexto
                context_files = []

                # A) Archivos subidos (Procesados con la nueva función robusta)
                if uploaded_files:
                    for up_file in uploaded_files:
                        file_content = read_file_content(up_file)
                        context_files.append(f"--- ARCHIVO: {up_file.name} ---\n{file_content}")

                # B) Contexto de Repositorio (Pasamos la URL y metadata al adapter)
                repo_data_for_adapter = None
                if st.session_state.repo_context:
                    repo_data_for_adapter = {
                        "url": st.session_state.repo_url,
                        "metadata": st.session_state.repo_metadata
                    }

                # LLAMADA AL ADAPTADOR (Que llama al API Server)
                response_payload = adapter.generate_response(
                    query=prompt,
                    context_files=context_files,
                    repo_context=repo_data_for_adapter,
                    chat_history=st.session_state.messages[:-1]
                )

                content = response_payload.get("response_content", "Error generando respuesta.")
                technical_doc = response_payload.get("technical_documentation")

                # Metadatos ELRS
                meta = {
                    "confidence": response_payload.get("elrs_confidence", 0),
                    "status": response_payload.get("elrs_status", "unknown"),
                    "gaps": response_payload.get("elrs_gaps", []),
                    "technical_documentation": technical_doc
                }

                # Renderizar respuesta usando la nueva función
                display_content_with_code_blocks(content)
                render_elrs_metrics(meta)

                # Guardar en historial
                st.session_state.messages.append({
                    "role": "assistant", 
                    "content": content,
                    "metadata": meta
                })

            except Exception as e:
                st.error(f"Error crítico: {e}")