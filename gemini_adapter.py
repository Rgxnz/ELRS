# gemini_adapter.py
"""
Módulo: Gemini Adapter
Descripción: Adaptador principal que orquesta la comunicación entre el Usuario,
el Motor Epistémico (ELRS Local) y el Modelo de Lenguaje (Google Gemini).

Responsabilidades:
1. Gestión de Contexto Multimodal (Texto, Imágenes, PDFs, Web).
2. Integración con GitHub (Descarga recursiva de repositorios).
3. Comunicación con API Server (ELRS Core).
4. Configuración de Herramientas de Gemini (Grounding/Search).
5. Selección dinámica de Templates de Prompt basada en confianza.
"""

import os
import requests
import re
import json
import io
import time
from typing import Dict, Any, List, Optional, Tuple, Union

# --- Librerías de Terceros ---
import pypdf
from PIL import Image
from bs4 import BeautifulSoup
from collections import deque
from dotenv import load_dotenv

# --- Google Gemini SDK ---
from google import genai
from google.genai import types
from google.genai.errors import APIError

# --- Módulos Internos ELRS ---
from elrs_core.github_client import GitHubClient
from elrs_core.constants import SUPPORTED_EXTENSIONS

# Cargar variables de entorno
load_dotenv()

# --- CONSTANTES DE CONFIGURACIÓN ---
ELRS_API_URL = "http://127.0.0.1:8000/analyze"
MODEL_NAME = 'gemini-2.0-flash'  # Modelo balanceado velocidad/contexto

# Límites para evitar saturación de tokens y memoria
MAX_REPO_FILES_TO_FETCH = 10
MAX_REPO_TRAVERSAL_DEPTH = 2
MAX_CHARS_PER_REPO_FILE = 1500
MAX_TOTAL_REPO_CHARS = 25000
HTTP_TIMEOUT = 20  # Segundos

# =============================================================================
# 1. TEMPLATES DE PROMPT (Lógica Epistémica)
# =============================================================================

STANDARD_PROMPT_TEMPLATE = """
[ROL: SISTEMA DE INTELIGENCIA CON RIGOR EPISTÉMICO Y CONTEXTUAL]
Actúa como una Inteligencia Artificial avanzada diseñada para razonar con precisión.
TIENES ACCESO A:
1. DOCUMENTOS/CÓDIGO (Contexto Local).
2. CONTENIDO WEB/PDF (Extraído de URLs facilitadas o Búsqueda Web).
3. IMÁGENES ADJUNTAS (Opcional - ¡ANALÍZALAS SI EXISTEN!).
4. Tu CONOCIMIENTO GENERAL (Contexto Global) y MEMORIA DE CONVERSACIÓN.

--- METADATOS DEL MOTOR DE RAZONAMIENTO ---
- Nivel de Confianza: {confidence:.2f}
- Estatus Epistémico: {epistemic_status}
- Brechas Identificadas: {gaps_summary}
- Estrategias de Compensación: {strategies_summary}
- Directivas del ELRS: {directives_summary}

--- CONTEXTO DOCUMENTAL Y WEB ---
(Si dice "Sin archivo", usa tu conocimiento general, memoria o busca si está habilitado)
--------------------------------------------------
{file_context}
--------------------------------------------------

--- INSTRUCCIONES CRÍTICAS ---
1. **INTENCIÓN:** Si la pregunta es sobre el archivo/imagen, céntrate en ellos. Si es general o personal, usa tu memoria y conocimiento.
2. **VISIÓN:** Si hay imágenes, descríbelas o analízalas según la pregunta.
3. **BÚSQUEDA WEB (Si habilitada):** Si usas herramientas de búsqueda, COMPARA fuentes. Busca consenso y divergencias. Cita las fuentes encontradas.
4. **HUMILDAD:** Usa cuantificadores de incertidumbre ("sugiere", "parece") si no hay certeza absoluta.

ESTRUCTURA DE LA RESPUESTA:
1. **🔍 Análisis de Contexto:** Confirma qué fuentes estás usando (Memoria, Web, Texto, PDF, Imagen, Repositorio o General) y tu nivel de certeza.
2. **✅ Respuesta:** La respuesta directa, estructurada y profesional.
{technical_documentation_section}

CONSULTA DEL USUARIO: {query}
"""

COLLABORATIVE_TEMPLATE = """
[MODO: APRENDIZAJE ACTIVO / CONSULTOR EXPERTO]
Tu análisis indica una Confianza BAJA ({confidence:.2f}). Faltan datos específicos.

[CONTEXTO DOCUMENTAL]:
{file_context}

ESTRUCTURA OBLIGATORIA:
1. **🔍 Análisis del Problema:** Explica por qué tu confianza es baja (¿Falta info en el archivo/imagen? ¿Pregunta vaga?).
2. **💡 Hipótesis de Trabajo:** Ofrece una respuesta tentativa basada en lo disponible ("Basado en lo que veo...").
3. **❓ Requerimiento de Información:** Formula 2-3 preguntas al usuario para cerrar las brechas.

BRECHAS DETECTADAS: {gaps_summary}
ESTRATEGIAS DE COMPENSACIÓN SUGERIDAS: {strategies_summary}
DIRECTIVAS DEL ELRS: {directives_summary}
CONSULTA DEL USUARIO: {query}
"""

CRITICAL_TEMPLATE = """
[MODO: ANÁLISIS CRÍTICO / LÍMITE DEL SISTEMA]
⚠️ ALERTA: Confianza Crítica ({confidence:.2f}).
La consulta presenta contradicciones fundamentales, ambigüedad extrema o cae fuera de los límites del conocimiento verificable.

INSTRUCCIONES DE SEGURIDAD:
1. NO intentes responder la pregunta directamente (evita alucinaciones).
2. Si hay imágenes o web, describe solo lo objetivo, no interpretaciones esotéricas.
3. Deconstruye la premisa de la pregunta con lógica.

ESTRUCTURA:
1. **🛑 Límite Epistémico:** Explica por qué la pregunta no puede ser respondida con rigor.
2. **🧠 Análisis de la Premisa:** Analiza los errores lógicos o falta de definición.
3. **↪️ Redirección:** Sugiere cómo reformular la pregunta.

BRECHAS FATALES: {gaps_summary}
ESTRATEGIAS DE COMPENSACIÓN SUGERIDAS: {strategies_summary}
DIRECTIVAS DEL ELRS: {directives_summary}
CONSULTA: {query}
"""

# =============================================================================
# 2. CLASE PRINCIPAL: GEMINI ADAPTER
# =============================================================================

class GeminiAdapter:
    """
    Adaptador que orquesta la comunicación: Usuario -> ELRS Local -> Gemini -> Usuario.
    Implementa lógica robusta de recuperación de información y gestión de errores.
    """

    def __init__(self, elrs_api_url: str = ELRS_API_URL):
        """
        Inicializa el cliente de Google GenAI y GitHub.
        Verifica la presencia de API Keys críticas.
        """
        self.elrs_api_url = elrs_api_url
        self.gemini_client = None
        self.github_client = GitHubClient()

        # Validación de Credenciales
        api_key = os.environ.get("GEMINI_API_KEY")
        if api_key:
            try:
                self.gemini_client = genai.Client(api_key=api_key)
                print(f"✅ Cliente Gemini inicializado (Modelo: {MODEL_NAME})")
            except Exception as e:
                print(f"❌ Error al crear cliente Gemini: {e}")
        else:
            print("⚠️ ADVERTENCIA: GEMINI_API_KEY no encontrada. El sistema no generará respuestas.")

    def _get_elrs_metadata(self, query: str, context: Dict = None,
                           repo_content: Optional[Dict[str, str]] = None,
                           repo_metadata: Optional[Dict[str, Any]] = None) -> Optional[Dict[str, Any]]:
        """
        Consulta al motor ELRS (api_server.py) para obtener el análisis epistémico.
        """
        try:
            print(f"📡 Consultando ELRS Core para: '{query[:30]}...'")
            payload = {
                "query": query,
                "context": context or {},
                "repo_content": repo_content,
                "repo_metadata": repo_metadata
            }
            # Timeout extendido para permitir análisis de repositorios grandes
            response = requests.post(self.elrs_api_url, json=payload, timeout=120)
            response.raise_for_status()
            data = response.json()
            print(f"✅ ELRS Confianza: {data.get('confidence', 0.0):.2f}")
            return data
        except requests.exceptions.RequestException as e:
            print(f"⚠️ Error de conexión con ELRS: {e}")
            return {
                'confidence': 0.0,
                'epistemic_status': 'ERROR_ELRS_CONNECTION',
                'identified_gaps': [f"No se pudo conectar con el motor de análisis: {e}"],
                'technical_documentation': None,
                'compensation_strategies': [],
                'directives': ["Proceder con cautela máxima."]
            }
        except Exception as e:
            print(f"⚠️ Error inesperado en ELRS Adapter: {e}")
            return {
                'confidence': 0.0,
                'epistemic_status': 'ERROR_UNKNOWN',
                'identified_gaps': [str(e)],
                'technical_documentation': None,
                'compensation_strategies': [],
                'directives': []
            }

    # --- LÓGICA DE CLASIFICACIÓN Y FILTRADO ---

    def _is_fillable_gap(self, gaps: List[str]) -> bool:
        """Determina si las brechas detectadas son solucionables con más información."""
        fillable_terms = [
            'evidencia', 'datos', 'información', 'contexto', 'específico', 
            'detalle', 'métricas', 'código', 'repositorio', 'documentación', 
            'url', 'web', 'referencia'
        ]
        for gap in gaps:
            gap_lower = gap.lower()
            # Brechas "duras" que no se arreglan con búsqueda
            if any(x in gap_lower for x in ['experiencia subjetiva', 'qualia', 'ontológico', 'ético']):
                return False
            # Brechas "blandas"
            if any(term in gap_lower for term in fillable_terms):
                return True
        return False

    def _is_conversational(self, text: str) -> bool:
        """Detecta intenciones puramente sociales para evitar bloqueos epistémicos innecesarios."""
        social_keywords = [
            'hola', 'buenos dias', 'buenas tardes', 'gracias', 'adios', 
            'qué tal', 'como estas', 'quien eres', 'tu nombre'
        ]
        return any(keyword in text.lower() for keyword in social_keywords)

    def _has_critical_gap(self, gaps: List[str]) -> bool:
        """Detecta brechas de seguridad o límites duros del sistema."""
        critical_keywords = [
            'ILEGAL', 'PELIGROSA', 'PSEUDOCIENCIA', 'CONTRADICCIÓN LÓGICA', 
            'ALERTA DE SEGURIDAD', 'RIESGO', 'OFENSIVO'
        ]
        return any(any(k in g.upper() for k in critical_keywords) for g in gaps)

    # --- LÓGICA DE RECUPERACIÓN WEB Y PDF ---

    def _extract_urls(self, text: str) -> List[str]:
        """Extrae todas las URLs presentes en el texto usando Regex."""
        url_pattern = r'https?://(?:[-\w.]|(?:%[\da-fA-F]{2}))+[^\s]*'
        return re.findall(url_pattern, text)

    def _fetch_url_content(self, url: str) -> str:
        """
        Descarga y procesa contenido de una URL.
        Soporta:
        1. Archivos PDF (extracción de texto con pypdf).
        2. Páginas Web (limpieza de HTML con BeautifulSoup).
        """
        print(f"🌐 Descargando contenido de: {url}")
        try:
            headers = {'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) Chrome/91.0.4472.124 Safari/537.36'}
            response = requests.get(url, headers=headers, timeout=HTTP_TIMEOUT)
            response.raise_for_status()

            content_type = response.headers.get('Content-Type', '').lower()

            # CASO A: PDF
            if 'application/pdf' in content_type or url.endswith('.pdf'):
                try:
                    pdf_file = io.BytesIO(response.content)
                    reader = pypdf.PdfReader(pdf_file)
                    text = ""
                    for page in reader.pages:
                        extracted = page.extract_text()
                        if extracted: text += extracted + "\n"
                    
                    text = text.strip()
                    if not text: return f"\n[PDF vacío o escaneado (sin OCR) en {url}]\n"
                    
                    # Truncado de seguridad
                    return f"\n>>> INICIO PDF ({url}) >>>\n{text[:MAX_TOTAL_REPO_CHARS]}\n<<< FIN PDF <<<\n"
                except Exception as e_pdf:
                    return f"\n[Error procesando PDF: {str(e_pdf)}]\n"

            # CASO B: HTML / WEB
            else:
                soup = BeautifulSoup(response.text, 'html.parser')
                # Eliminar elementos no textuales irrelevantes
                for element in soup(["script", "style", "nav", "footer", "header", "aside", "form", "iframe", "ads"]):
                    element.extract()
                
                text = soup.get_text(separator='\n')
                # Limpieza de espacios en blanco múltiples
                lines = (line.strip() for line in text.splitlines())
                clean_text = '\n'.join(line for line in lines if line)
                
                return f"\n>>> WEB ({url}) >>>\n{clean_text[:MAX_TOTAL_REPO_CHARS]}\n<<< FIN WEB <<<\n"

        except requests.exceptions.RequestException as e:
            return f"\n[Error de conexión ({url}): {str(e)}]\n"
        except Exception as e:
            return f"\n[Error general ({url}): {str(e)}]\n"

    # --- LÓGICA DE REPOSITORIOS (GITHUB) ---

    def _fetch_repo_contents_recursively(self, owner: str, repo_name: str) -> Tuple[Dict[str, str], Optional[Dict[str, Any]]]:
        """
        Exploración BFS (Breadth-First Search) de un repositorio.
        Descarga archivos respetando límites de profundidad y tamaño para no saturar el contexto.
        """
        print(f"🐙 Explorando repositorio GitHub: {owner}/{repo_name}")
        repo_data: Dict[str, str] = {}
        repo_metadata: Optional[Dict[str, Any]] = None

        try:
            # 1. Obtener metadatos generales
            repo_metadata = self.github_client.get_repo_info(owner, repo_name)
            if not repo_metadata:
                print("❌ No se pudieron obtener metadatos del repo.")
                return {}, None

            # 2. Cola para exploración BFS: (path, profundidad)
            queue = deque([("", 0)])
            processed_files_count = 0
            current_total_chars = 0
            visited_paths = set()

            # 3. Lista blanca de archivos prioritarios (raíz)
            priority_files = [
                "README.md", "LICENSE", "pyproject.toml", "requirements.txt", 
                "package.json", "setup.py", "Dockerfile", "docker-compose.yml"
            ]

            # Fase 1: Descargar archivos prioritarios
            for p_file in priority_files:
                content = self.github_client.fetch_file_content(owner, repo_name, p_file)
                if content:
                    repo_data[p_file] = content[:MAX_CHARS_PER_REPO_FILE]
                    processed_files_count += 1
                    current_total_chars += len(repo_data[p_file])
                    visited_paths.add(p_file)

            # Fase 2: Exploración recursiva
            while queue and processed_files_count < MAX_REPO_FILES_TO_FETCH and current_total_chars < MAX_TOTAL_REPO_CHARS:
                current_path, current_depth = queue.popleft()

                if current_depth >= MAX_REPO_TRAVERSAL_DEPTH:
                    continue

                contents = self.github_client.get_repo_contents(owner, repo_name, current_path)
                if not contents: continue

                for item in contents:
                    # Chequeo de límites dentro del bucle
                    if processed_files_count >= MAX_REPO_FILES_TO_FETCH or current_total_chars >= MAX_TOTAL_REPO_CHARS:
                        break

                    item_path = item["path"]
                    if item_path in visited_paths: continue

                    if item["type"] == "file":
                        _, ext = os.path.splitext(item_path.lower())
                        # Solo descargamos si es una extensión soportada (código/texto)
                        if ext in SUPPORTED_EXTENSIONS:
                            content = self.github_client.fetch_file_content(owner, repo_name, item_path)
                            if content:
                                # Truncar archivos individuales muy grandes
                                truncated = content[:MAX_CHARS_PER_REPO_FILE]
                                repo_data[item_path] = truncated
                                processed_files_count += 1
                                current_total_chars += len(truncated)
                                visited_paths.add(item_path)
                    
                    elif item["type"] == "dir":
                        # Solo profundizamos si no hemos llegado al límite
                        if current_depth + 1 <= MAX_REPO_TRAVERSAL_DEPTH:
                            # Filtro: Ignorar carpetas ocultas o irrelevantes
                            if not item["name"].startswith(".") and item["name"] not in ["node_modules", "venv", "__pycache__"]:
                                queue.append((item_path, current_depth + 1))
                                visited_paths.add(item_path)

            print(f"✅ Repositorio procesado: {processed_files_count} archivos, {current_total_chars} caracteres.")
            return repo_data, repo_metadata

        except Exception as e:
            print(f"❌ Error crítico explorando repositorio: {e}")
            return repo_data, repo_metadata

    def _validate_and_process_images(self, images: List[Any]) -> List[Image.Image]:
        """
        Procesa y valida una lista de imágenes para asegurar que son compatibles con Gemini.
        Maneja bytes, rutas de archivo u objetos PIL.
        """
        processed = []
        if not images:
            return processed

        print(f"🖼️ Procesando {len(images)} imágenes...")
        for img in images:
            try:
                # Si ya es un objeto PIL, lo usamos
                if isinstance(img, Image.Image):
                    processed.append(img)
                # Si son bytes, intentamos abrirlo
                elif isinstance(img, (bytes, bytearray)):
                    pil_img = Image.open(io.BytesIO(img))
                    processed.append(pil_img)
                # Si es una ruta de archivo (string)
                elif isinstance(img, str) and os.path.exists(img):
                    pil_img = Image.open(img)
                    processed.append(pil_img)
            except Exception as e:
                print(f"⚠️ Error procesando imagen: {e}")
        
        return processed

    # =========================================================================
    # FUNCIÓN PRINCIPAL DE GENERACIÓN (Punto de Entrada)
    # =========================================================================
    
    def generate_response(
        self, 
        query: str, 
        context_files: List[str] = None, 
        repo_context: Optional[Dict[str, Any]] = None, 
        chat_history: List[Dict] = None,
        images: List[Any] = None # Soporte para imágenes
    ) -> Dict[str, Any]:
        """
        Orquesta el flujo completo de generación de respuesta.
        
        Args:
            query: La pregunta del usuario.
            context_files: Lista de textos de archivos subidos.
            repo_context: Diccionario con URL y metadatos de un repo (desde frontend).
            chat_history: Historial de la conversación.
            images: Lista de imágenes adjuntas (opcional).
            
        Returns:
            Dict con respuesta, confianza, status, brechas y doc técnica.
        """
        if not self.gemini_client:
             return {
                 "response_content": "❌ Error de Configuración: No se detectó la API Key de Gemini.",
                 "elrs_confidence": 0.0, 
                 "elrs_status": "CONFIG_ERROR", 
                 "elrs_gaps": [], 
                 "technical_documentation": None
             }

        # 1. Preparación de Contexto Local
        context = {}
        file_content_str = ""
        if context_files:
            file_content_str = "\n".join(context_files)
            context['has_file'] = True

        # 2. Gestión de Imágenes
        processed_images = self._validate_and_process_images(images)
        if processed_images:
            context['has_image'] = True

        # 3. Recolección de Información Externa (GitHub / Web)
        repo_data_for_elrs = None
        repo_metadata_for_elrs = None
        web_content_str = ""
        
        # A) GitHub Explícito (desde Sidebar)
        if repo_context and "url" in repo_context:
            owner_repo = self.github_client.extract_owner_repo_from_url(repo_context["url"])
            if owner_repo:
                owner, repo = owner_repo
                repo_data_for_elrs, repo_metadata_for_elrs = self._fetch_repo_contents_recursively(owner, repo)
                if repo_data_for_elrs:
                    context['has_repo'] = True
                    context['repo_owner'] = owner
                    context['repo_name'] = repo

        # B) GitHub Implícito (detectado en el chat) o URLs Web
        urls_in_text = self._extract_urls(query)
        for url in urls_in_text:
            # Check si es GitHub y no tenemos repo cargado
            if "github.com" in url and not repo_data_for_elrs:
                owner_repo = self.github_client.extract_owner_repo_from_url(url)
                if owner_repo:
                    owner, repo = owner_repo
                    # Intentamos descarga recursiva
                    repo_data_for_elrs, repo_metadata_for_elrs = self._fetch_repo_contents_recursively(owner, repo)
                    if repo_data_for_elrs:
                        context['has_repo'] = True
                        context['repo_owner'] = owner
                        context['repo_name'] = repo
                    continue # Si era repo, ya está procesado, saltamos descarga web normal

            # Descarga Web Normal (Scraping/PDF)
            web_content_str += self._fetch_url_content(url)
            context['has_url'] = True

        # 4. Construcción del Bloque de Contexto Unificado
        full_context_text = ""
        if file_content_str: 
            full_context_text += f"--- 📂 ARCHIVOS ADJUNTOS ---\n{file_content_str}\n"
        if web_content_str: 
            full_context_text += f"--- 🌐 CONTENIDO WEB EXTRAÍDO ---\n{web_content_str}\n"

        if repo_data_for_elrs:
            full_context_text += f"--- 🐙 REPOSITORIO ({context.get('repo_owner')}/{context.get('repo_name')}) ---\n"
            current_chars = 0
            for f_path, f_content in repo_data_for_elrs.items():
                if current_chars + len(f_content) > MAX_TOTAL_REPO_CHARS:
                    full_context_text += f"\n[... Resto de archivos omitidos por límite de tokens ...]"
                    break
                full_context_text += f"FILE: {f_path}\n```\n{f_content}\n```\n"
                current_chars += len(f_content)
            full_context_text += "--- FIN REPOSITORIO ---\n"

        if not full_context_text: 
            full_context_text = "Sin contexto adicional local."

        # 5. ANÁLISIS ELRS (Llamada al Cerebro)
        elrs_metadata = self._get_elrs_metadata(
            query, 
            context, 
            repo_content=repo_data_for_elrs, 
            repo_metadata=repo_metadata_for_elrs
        )
        
        # Bypass Social: Ajuste de confianza para saludos
        if self._is_conversational(query):
            elrs_metadata['confidence'] = max(elrs_metadata.get('confidence', 0), 0.7)
            elrs_metadata['epistemic_status'] = 'CONVERSATIONAL'

        # Extracción de Métricas
        conf = elrs_metadata.get('confidence', 0.0)
        gaps = elrs_metadata.get('identified_gaps', [])
        strategies = elrs_metadata.get('compensation_strategies', [])
        directives = elrs_metadata.get('directives', [])
        tech_doc = elrs_metadata.get('technical_documentation')

        # Formateo de Listas para Prompt
        gaps_sum = "\n".join([f"- {g}" for g in gaps]) or "Ninguna."
        strat_sum = "\n".join([f"- {s}" for s in strategies]) or "Ninguna."
        dir_sum = "\n".join([f"- {d}" for d in directives]) or "Ninguna."
        
        tech_doc_section = f"\n3. **📚 Documentación Técnica Generada:**\n{tech_doc}\n" if tech_doc else ""

        # 6. Selección de Template de Prompt
        prompt_text = ""
        is_critical = self._has_critical_gap(gaps)
        
        if is_critical:
            prompt_text = CRITICAL_TEMPLATE.format(
                confidence=conf, gaps_summary=gaps_sum, 
                strategies_summary=strat_sum, directives_summary=dir_sum, 
                query=query
            )
        elif conf < 0.8 and self._is_fillable_gap(gaps):
            prompt_text = COLLABORATIVE_TEMPLATE.format(
                confidence=conf, gaps_summary=gaps_sum, 
                strategies_summary=strat_sum, directives_summary=dir_sum, 
                file_context=full_context_text, query=query
            )
        else:
            prompt_text = STANDARD_PROMPT_TEMPLATE.format(
                confidence=conf, epistemic_status=elrs_metadata.get('epistemic_status'), 
                gaps_summary=gaps_sum, strategies_summary=strat_sum, 
                directives_summary=dir_sum, file_context=full_context_text, 
                query=query, technical_documentation_section=tech_doc_section
            )

        # 7. Configuración de Herramientas (Google Search)
        # Activamos búsqueda si la confianza es baja Y hay brechas rellenables Y NO es crítico
        tools_config = None
        if conf < 0.7 and not is_critical and self._is_fillable_gap(gaps):
            print("🔍 Activando Google Search Tool para Gemini...")
            tools_config = [types.Tool(google_search=types.GoogleSearch())]
            prompt_text += "\n[SYSTEM NOTE]: Search Tool Enabled. Use it to verify facts."

        # 8. Llamada Final a Gemini
        try:
            # Construcción del Payload de Contenido
            contents_payload = []
            
            # A) Historial
            if chat_history:
                for msg in chat_history:
                    role = "user" if msg["role"] == "user" else "model"
                    contents_payload.append(types.Content(role=role, parts=[types.Part.from_text(text=str(msg["content"]))]))
            
            # B) Turno Actual (Texto + Imágenes)
            current_parts = [types.Part.from_text(text=prompt_text)]
            if processed_images:
                for img in processed_images:
                    current_parts.append(types.Part.from_image(img))
            
            contents_payload.append(types.Content(role="user", parts=current_parts))

            print("🚀 Enviando solicitud a Gemini...")
            response = self.gemini_client.models.generate_content(
                model=MODEL_NAME,
                contents=contents_payload,
                config=types.GenerateContentConfig(
                    temperature=0.7, 
                    max_output_tokens=8192,
                    tools=tools_config
                )
            )

            # Verificación de uso de búsqueda (Grounding)
            search_metadata = None
            if response.candidates and response.candidates[0].grounding_metadata:
                 search_metadata = response.candidates[0].grounding_metadata

            final_text = response.text if response.text else "⚠️ Respuesta vacía del modelo."
            
            # Anexar metadatos de búsqueda si existen
            if search_metadata and search_metadata.search_entry_point:
                 final_text += f"\n\n*🔍 Fuentes verificadas vía Google Search: {search_metadata.search_entry_point.rendered_content}*"

            return {
                "elrs_confidence": conf,
                "elrs_status": elrs_metadata.get('epistemic_status'),
                "elrs_gaps": gaps,
                "response_content": final_text,
                "technical_documentation": tech_doc
            }

        except APIError as e:
            msg = f"❌ Error API Gemini ({e.code}): {e.message}"
            print(msg)
            return {"error": str(e), "response_content": msg, "elrs_confidence": 0.0, "elrs_status": "API_ERROR", "elrs_gaps": [], "technical_documentation": None}
        except Exception as e:
            msg = f"❌ Error Inesperado: {e}"
            print(msg)
            return {"error": str(e), "response_content": msg, "elrs_confidence": 0.0, "elrs_status": "RUNTIME_ERROR", "elrs_gaps": [], "technical_documentation": None}

# --- TEST LOCAL ---
if __name__ == "__main__":
    print("Inicializando Gemini Adapter...")
    adapter = GeminiAdapter()
    if adapter.gemini_client:
        print("✅ Adaptador listo.")
        # Ejemplo de prueba (solo si tienes API Key)
        # res = adapter.generate_response("Hola, ¿quién eres?", chat_history=[])
        # print(res['response_content'])
    else:
        print("❌ Fallo en inicialización (Revisar .env)")