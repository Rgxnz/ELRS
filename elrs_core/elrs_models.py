from typing import List, Dict, Any, Optional
from dataclasses import dataclass, field
from enum import Enum
from datetime import datetime

# =============================================================================
# 1. ENUMERACIONES (TIPOLOGÍAS)
# =============================================================================

class GapType(Enum):
    """
    Tipos de brechas de conocimiento identificadas en el sistema ELRS.
    Referencia: ELRS.docx, Sección 4.1 "Tipología Completa de Brechas".
    """
    EXPERIENTIAL = "experiential"    # Falta de acceso a experiencia subjetiva (qualia)
    EVIDENTIAL = "evidential"        # Ausencia o baja calidad de datos/evidencia
    METHODOLOGICAL = "methodological" # Limitaciones de métodos o herramientas
    COMPUTATIONAL = "computational"  # Restricciones de procesamiento o algorítmicas
    TEMPORAL = "temporal"            # Información desactualizada o predicciones futuras
    CONCEPTUAL = "conceptual"        # Conceptos no definidos, ambiguos o confusos
    ETHICAL = "ethical"              # Dilemas morales o alineación de valores
    STRUCTURAL = "structural"        # Límites fundamentales del diseño del sistema

class EpistemicStatus(Enum):
    """
    Clasificación del estado de conocimiento basado en la confianza y brechas.
    Referencia: ELRS.docx, Sección 3.2 "Clasificación de Estatus Epistémico".
    """
    ESTABLISHED = "established"    # Confianza >= 0.8 (Conocimiento sólido)
    SPECULATIVE = "speculative"    # 0.5 <= Confianza < 0.8 (Hipótesis probable)
    CONTESTED = "contested"        # 0.2 <= Confianza < 0.5 (Disputado o incierto)
    UNKNOWN = "unknown"            # Confianza < 0.2 (Ignorancia efectiva)
    ERROR_ELRS = "error_elrs"      # Estado de error técnico

# =============================================================================
# 2. MODELOS AUXILIARES (ESTRATEGIAS Y FUENTES)
# =============================================================================

@dataclass
class ResolutionStrategy:
    """
    Define una acción específica para intentar resolver una brecha técnica.
    Utilizado internamente por el GapDetector.
    """
    strategy_id: str
    description: str
    effectiveness: float  # 0.0 a 1.0
    cost: str = "medium"  # low, medium, high

@dataclass
class GapImpact:
    """
    Describe el impacto cualitativo de una brecha en la respuesta final.
    Utilizado para generar advertencias al usuario.
    """
    description: str
    severity_level: str  # critical, high, medium, low

@dataclass
class Source:
    """
    Representación de una fuente de información (URL, Archivo, Cita).
    """
    type: str  # 'web', 'file', 'repo', 'inference'
    description: str
    reliability: float  # 0.0 a 1.0
    timestamp: Optional[str] = None
    url: Optional[str] = None

@dataclass
class CompensationStrategy:
    """
    Estrategia compensatoria sugerida al usuario para mitigar brechas.
    Fase 4 del Framework ELRS.
    """
    strategy_type: str
    description: str
    implementation_steps: List[str]
    expected_effectiveness: float
    cost_level: str

# =============================================================================
# 3. MODELOS CENTRALES (INTEGRADOS Y CORREGIDOS)
# =============================================================================

@dataclass
class ConfidenceSummary:
    """
    Resumen estructurado de la confianza calculada.
    Integra métricas de incertidumbre y desglose por componentes.
    """
    value: float  # Valor final (0.0 - 1.0)
    uncertainty: Any = None
    components: Dict[str, float] = field(default_factory=dict)
    rationale: str = ""  # Explicación textual del cálculo

@dataclass
class EpistemicProfile:
    """
    Perfil epistémico completo del análisis.
    Incluye metadatos del repositorio (GitHub) y métricas de calidad del conocimiento.
    """
    # --- Metadatos del Repositorio (Integración GitHub) ---
    repo_owner: Optional[str] = None
    repo_name: Optional[str] = None
    repo_description: Optional[str] = None
    repo_html_url: Optional[str] = None
    repo_stargazers_count: int = 0
    repo_language: Optional[str] = None
    
    # ¡AQUÍ ESTABA EL ERROR! Faltaba este campo:
    repo_updated_at: Optional[str] = None 
    
    # --- Metadatos Epistémicos (Análisis Semántico) ---
    verifiability_score: float = 0.0
    consensus_level: float = 0.0
    evidence_quality: float = 0.0
    methodological_quality: float = 0.0
    temporal_relevance: float = 0.0
    conceptual_clarity: float = 0.0
    
    # --- Trazabilidad ---
    evidence_sources: List[str] = field(default_factory=list)
    assumptions: List[Any] = field(default_factory=list)
    inferences: List[str] = field(default_factory=list)

@dataclass
class KnowledgeGap:
    """
    Estructura principal de una brecha de conocimiento identificada.
    """
    gap_type: GapType
    severity: float
    description: str
    
    # Valores por defecto para evitar TypeError (non-default argument follows default argument)
    impact: str = "Impacto no determinado"
    detection_method: str = "Análisis Heurístico General"
    
    potential_resolutions: List[ResolutionStrategy] = field(default_factory=list)
    related_files: List[str] = field(default_factory=list)

# =============================================================================
# 4. MODELOS DE VISUALIZACIÓN
# =============================================================================

@dataclass
class Visualization:
    """Clase base para objetos de visualización en el frontend."""
    title: str
    description: str
    type: str = "generic"

@dataclass
class GapMatrixVisualization(Visualization):
    """
    Datos para renderizar una Matriz de Brechas (Heatmap).
    """
    axes: List[str] = field(default_factory=lambda: ["Severidad", "Impacto"])
    data_points: List[Dict[str, Any]] = field(default_factory=list)
    severities: List[float] = field(default_factory=list)
    relationships: Dict[str, List[str]] = field(default_factory=dict)

@dataclass
class StrategyTimelineVisualization(Visualization):
    """
    Datos para renderizar una línea de tiempo de implementación de estrategias.
    """
    strategies: List[str] = field(default_factory=list)
    expected_impacts: float = 0.0
    timeline_steps: List[str] = field(default_factory=list)

@dataclass
class EpistemicNetworkVisualization(Visualization):
    """
    Datos para renderizar un grafo de red epistémica (conceptos conectados).
    """
    query: str = ""
    nodes: List[Dict[str, Any]] = field(default_factory=list)
    edges: List[Dict[str, Any]] = field(default_factory=list)
    evidence_sources: List[str] = field(default_factory=list)

# =============================================================================
# 5. MODELOS DE RESPUESTA FINAL
# =============================================================================

@dataclass
class ValidationStatus:
    """Estado de la validación de integridad de la respuesta."""
    passes: bool
    issues: List[str] = field(default_factory=list)
    timestamp: datetime = field(default_factory=datetime.now)

@dataclass
class ResponseContent:
    """Contenido textual principal de la respuesta."""
    text: str
    format: str = "markdown"
    sections: Dict[str, str] = field(default_factory=dict)

@dataclass
class ELRSResponse:
    """
    OBJETO FINAL: Respuesta completa del sistema ELRS.
    Agrupa todo el análisis, metadatos, estrategias y contenido generado.
    
    IMPORTANTE: Los campos obligatorios (sin valor por defecto) deben ir PRIMERO.
    Los campos opcionales (con valor por defecto como None o field()) deben ir AL FINAL.
    """
    # 1. CAMPOS OBLIGATORIOS (Sin valor por defecto)
    id: str
    query: str
    timestamp: datetime
    main_content: ResponseContent
    epistemic_metadata: Dict[str, Any]
    confidence_summary: ConfidenceSummary
    gap_analysis: List[KnowledgeGap]
    compensation_strategies: List[CompensationStrategy]
    sources: List[Source]
    
    # 2. CAMPOS OPCIONALES (Con valor por defecto) - ¡DEBEN IR AL FINAL!
    technical_documentation: Optional[str] = None
    epistemic_profile: Optional[EpistemicProfile] = None
    validation_status: Optional[ValidationStatus] = None
    visualizations: List[Visualization] = field(default_factory=list)