# api_server.py
"""
Módulo: API Server (Backend ELRS)
Descripción: Expone el motor de análisis epistémico a través de una API REST rápida.
Orquesta la recepción de consultas, la ejecución del análisis y la devolución de resultados estructurados.
"""

import uvicorn
import logging
import time
from fastapi import FastAPI, HTTPException, Request
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field
from typing import Dict, Optional, Any, List

# --- Importaciones del Núcleo ELRS (Asegúrate de que elrs_core existe) ---
from elrs_core.analyzer import EpistemicAnalyzer
from elrs_core.elrs_models import EpistemicStatus

# 1. Configuración de Logging Robusta
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
    handlers=[logging.StreamHandler()]
)
logger = logging.getLogger("ELRS_API")

# 2. Definición de la Aplicación
app = FastAPI(
    title="ELRS Cognitive Engine API",
    description="Backend de razonamiento epistémico para validación de conocimiento y detección de brechas.",
    version="2.5.0"
)

# 3. Configuración de CORS (CRÍTICO: Las líneas que faltaban)
# Esto permite que el Frontend (Streamlit) hable con el Backend sin bloqueos del navegador.
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # En producción, cambiar esto por la URL específica del frontend
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# --- Modelos de Datos (Pydantic) ---

class AnalyzeRequest(BaseModel):
    """Estructura de la petición entrante."""
    query: str = Field(..., description="La consulta del usuario a analizar.")
    context: Dict[str, Any] = Field(default_factory=dict, description="Metadatos del contexto (archivos, urls).")
    repo_content: Optional[Dict[str, str]] = Field(None, description="Contenido de archivos del repositorio (si aplica).")
    repo_metadata: Optional[Dict[str, Any]] = Field(None, description="Metadatos de la API de GitHub.")

class AnalyzeResponse(BaseModel):
    """Estructura garantizada de la respuesta."""
    confidence: float
    epistemic_status: str
    identified_gaps: List[str]
    compensation_strategies: List[str]
    directives: List[str]
    technical_documentation: Optional[str] = None
    processing_time_ms: float

# --- Endpoints ---

@app.get("/")
def root():
    """Endpoint raíz para verificación rápida."""
    return {"system": "ELRS Engine", "status": "online", "version": "2.5.0"}

@app.get("/health")
def health_check():
    """Endpoint de salud para monitoreo."""
    return {"status": "healthy", "components": {"analyzer": "ready"}}

@app.post("/analyze", response_model=AnalyzeResponse)
async def analyze_endpoint(request: AnalyzeRequest):
    """
    Endpoint principal: Motor de Razonamiento.
    Recibe: Query + Contexto
    Devuelve: Análisis Epistémico Completo
    """
    start_time = time.time()
    
    try:
        logger.info(f"⚡ Solicitud recibida: '{request.query[:50]}...' | Contexto: {request.context.keys()}")

        # A. Instanciar Analizador
        # (Se hace por petición para asegurar estado limpio, aunque podría ser singleton)
        analyzer = EpistemicAnalyzer()

        # B. Ejecutar Análisis (Usando la función correcta .analyze)
        # Aquí es donde corregimos el error 'analyze_claim' del turno anterior
        analysis_results = analyzer.analyze(
            query=request.query,
            context=request.context,
            repo_content=request.repo_content,
            repo_metadata=request.repo_metadata
        )

        # C. Determinar Estatus (Lógica de Mapeo)
        status_enum = EpistemicStatus.UNKNOWN
        val = analysis_results.confidence.value
        
        if val >= 0.8: status_enum = EpistemicStatus.ESTABLISHED
        elif val >= 0.5: status_enum = EpistemicStatus.SPECULATIVE
        elif val >= 0.2: status_enum = EpistemicStatus.CONTESTED
        
        # D. Construir Respuesta
        processing_time = (time.time() - start_time) * 1000
        
        response = AnalyzeResponse(
            confidence=analysis_results.confidence.value,
            epistemic_status=status_enum.value,
            identified_gaps=[gap.description for gap in analysis_results.gaps],
            compensation_strategies=[strat.description for strat in analysis_results.strategies],
            directives=analysis_results.directives,
            technical_documentation=analysis_results.technical_documentation,
            processing_time_ms=round(processing_time, 2)
        )

        logger.info(f"✅ Análisis finalizado en {processing_time:.2f}ms. Confianza: {response.confidence}")
        return response

    except Exception as e:
        logger.error(f"🔥 Error CRÍTICO procesando solicitud: {e}", exc_info=True)
        # Devolvemos un fallo controlado
        return AnalyzeResponse(
            confidence=0.0,
            epistemic_status="ERROR_ELRS",
            identified_gaps=[f"Fallo interno del motor: {str(e)}"],
            compensation_strategies=["Contactar soporte técnico", "Reintentar con consulta simplificada"],
            directives=["Error crítico de sistema."],
            technical_documentation=None,
            processing_time_ms=round((time.time() - start_time) * 1000, 2)
        )

if __name__ == "__main__":
    # Configuración de ejecución directa
    print("🚀 Arrancando servidor ELRS API en puerto 8000...")
    uvicorn.run(app, host="127.0.0.1", port=8000)