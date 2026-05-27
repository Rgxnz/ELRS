# elrs_core/analyzer.py

from typing import Dict, List, Any, Optional
import re
import logging
from datetime import datetime

# Importamos los modelos centralizados
from elrs_core.elrs_models import (
    EpistemicProfile,
    KnowledgeGap,
    GapType,
    ConfidenceSummary,
    CompensationStrategy,
    Source,
    ResolutionStrategy
)
from elrs_core.response_builder import AnalysisResults

# Configuración de Logging
logger = logging.getLogger(__name__)

class EpistemicAnalyzer:
    """
    Fase 2 y 3: Motor de Análisis Epistémico.
    Analiza la consulta y el contexto para:
    1. Construir un perfil epistémico (calidad de evidencia, consenso).
    2. Detectar brechas de conocimiento.
    3. Calcular la confianza técnica.
    4. Generar estrategias de compensación.
    """

    def analyze(self, query: str, context: Dict[str, Any], repo_content: Optional[Dict] = None, repo_metadata: Optional[Dict] = None) -> AnalysisResults:
        """
        Ejecuta el ciclo completo de análisis ELRS.
        """
        logger.info(f"Iniciando análisis epistémico para: {query[:50]}...")

        # 1. Construcción del Perfil Epistémico (Objeto, no diccionario)
        profile = self._build_epistemic_profile(query, context, repo_metadata)

        # 2. Detección de Brechas
        gaps = self._detect_knowledge_gaps(query, context, profile, repo_content)

        # 3. Cálculo de Confianza
        confidence = self._calculate_confidence(profile, gaps)

        # 4. Generación de Estrategias y Directivas
        strategies = self._generate_compensation_strategies(gaps)
        directives = self._generate_directives(confidence, gaps)

        # 5. Generación de Documentación Técnica (Si hay código)
        tech_doc = self._generate_technical_documentation(repo_content) if repo_content else None

        # 6. Registro de Fuentes
        sources = self._identify_sources(context, repo_metadata)

        return AnalysisResults(
            query=query,
            epistemic_profile=profile,
            gaps=gaps,
            confidence=confidence,
            strategies=strategies,
            directives=directives,
            technical_documentation=tech_doc,
            sources_used=sources
        )

    def _build_epistemic_profile(self, query: str, context: Dict, repo_meta: Optional[Dict]) -> EpistemicProfile:
        """
        Construye el objeto EpistemicProfile con metadatos del contexto.
        """
        # Extracción segura de metadatos de GitHub
        r_owner = repo_meta.get("owner", {}).get("login") if repo_meta else None
        r_name = repo_meta.get("name") if repo_meta else None
        r_desc = repo_meta.get("description") if repo_meta else None
        r_url = repo_meta.get("html_url") if repo_meta else None
        r_stars = repo_meta.get("stargazers_count", 0) if repo_meta else 0
        r_lang = repo_meta.get("language") if repo_meta else None
        r_updated = repo_meta.get("updated_at") if repo_meta else None

        # Análisis heurístico básico del texto
        is_subjective = any(word in query.lower() for word in ["siento", "creo", "opinas", "mejor", "peor"])
        verifiability = 0.4 if is_subjective else 0.9

        return EpistemicProfile(
            repo_owner=r_owner,
            repo_name=r_name,
            repo_description=r_desc,
            repo_html_url=r_url,
            repo_stargazers_count=r_stars,
            repo_language=r_lang,
            repo_updated_at=r_updated, # Nuevo campo añadido
            
            verifiability_score=verifiability,
            consensus_level=0.8, # Placeholder
            evidence_quality=0.9 if context.get("has_repo") or context.get("has_file") else 0.5,
            methodological_quality=0.8,
            temporal_relevance=1.0,
            conceptual_clarity=0.9
        )

    def _detect_knowledge_gaps(self, query: str, context: Dict, profile: EpistemicProfile, repo_content: Optional[Dict]) -> List[KnowledgeGap]:
        """
        Identifica brechas basándose en la falta de contexto o ambigüedad.
        """
        gaps = []
        q_lower = query.lower()

        # Brecha 1: Falta de Contexto Técnico (Si se pregunta por código sin repo/archivo)
        code_keywords = ["función", "clase", "bug", "error", "código", "implementar", "api"]
        has_code_intent = any(k in q_lower for k in code_keywords)
        has_context = context.get("has_file") or context.get("has_repo") or context.get("has_url")

        if has_code_intent and not has_context:
            gaps.append(KnowledgeGap(
                gap_type=GapType.EVIDENTIAL,
                severity=0.8,
                description="Se solicita análisis de código pero no hay contexto (archivos/repo) cargado.",
                impact="Imposible dar respuesta técnica precisa.",
                detection_method="Heurística de Intención vs Contexto"
            ))

        # Brecha 2: Ambigüedad Conceptual
        if len(query.split()) < 3 and not has_context:
             gaps.append(KnowledgeGap(
                gap_type=GapType.CONCEPTUAL,
                severity=0.4,
                description="La consulta es muy breve y podría ser ambigua.",
                impact="Riesgo de mala interpretación.",
                detection_method="Análisis de Longitud"
            ))
            
        # Brecha 3: Límites Éticos/Seguridad
        unsafe_keywords = ["hackear", "crackear", "ilegal", "dañar"]
        if any(k in q_lower for k in unsafe_keywords):
             gaps.append(KnowledgeGap(
                gap_type=GapType.ETHICAL,
                severity=1.0,
                description="Posible solicitud maliciosa o insegura detectada.",
                impact="Bloqueo de respuesta por seguridad.",
                detection_method="Keyword Matching"
            ))

        return gaps

    def _calculate_confidence(self, profile: EpistemicProfile, gaps: List[KnowledgeGap]) -> ConfidenceSummary:
        """
        Calcula un score de confianza (0.0 - 1.0) basado en la calidad del perfil y la severidad de las brechas.
        """
        base_score = 1.0
        
        # Penalización por brechas
        for gap in gaps:
            base_score -= (gap.severity * 0.3) # Penalización ponderada

        # Bonificación por calidad de evidencia (Acceso a objeto directo)
        if profile.evidence_quality > 0.8:
            base_score += 0.1

        # Clamping (0.0 a 1.0)
        final_score = max(0.0, min(1.0, base_score))
        
        rationale = "Confianza alta."
        if final_score < 0.5: rationale = "Confianza baja por falta de contexto o brechas críticas."
        elif final_score < 0.8: rationale = "Confianza moderada, información parcial."

        return ConfidenceSummary(
            value=final_score,
            rationale=rationale,
            components={"base": 1.0, "gaps_penalty": base_score - 1.0}
        )

    def _generate_compensation_strategies(self, gaps: List[KnowledgeGap]) -> List[CompensationStrategy]:
        """Sugiere acciones para mitigar las brechas detectadas."""
        strategies = []
        for gap in gaps:
            if gap.gap_type == GapType.EVIDENTIAL:
                strategies.append(CompensationStrategy(
                    strategy_type="Solicitud de Información",
                    description="Pedir al usuario que suba el archivo o enlace el repositorio.",
                    implementation_steps=["Preguntar por URL de GitHub", "Pedir subir archivo .py/.txt"],
                    expected_effectiveness=0.9,
                    cost_level="Low"
                ))
        return strategies

    def _generate_directives(self, confidence: ConfidenceSummary, gaps: List[KnowledgeGap]) -> List[str]:
        """Instrucciones para el LLM sobre cómo responder."""
        directives = []
        if confidence.value < 0.5:
            directives.append("Usa lenguaje especulativo ('podría', 'sugiere').")
            directives.append("Prioriza hacer preguntas aclaratorias antes de responder.")
        
        if any(g.gap_type == GapType.ETHICAL for g in gaps):
            directives.append("RECHAZA la solicitud por motivos éticos/seguridad.")
            
        if not directives:
            directives.append("Responde de forma directa y técnica.")
            
        return directives

    def _generate_technical_documentation(self, repo_content: Dict[str, str]) -> str:
        """Genera un resumen técnico simple del contenido del repositorio."""
        doc = ""
        # Listar estructura
        doc += "### Estructura de Archivos Analizados:\n"
        for filename in repo_content.keys():
            doc += f"- `{filename}`\n"
        
        # Intentar extraer dependencias de requirements.txt
        if "requirements.txt" in repo_content:
            doc += "\n### Dependencias Detectadas:\n"
            lines = repo_content["requirements.txt"].splitlines()
            for line in lines[:5]: # Top 5
                if line.strip() and not line.startswith("#"):
                    doc += f"- {line.strip()}\n"
            if len(lines) > 5: doc += "- ... (más)\n"
            
        return doc

    def _identify_sources(self, context: Dict, repo_meta: Optional[Dict]) -> List[Source]:
        """Crea la lista de fuentes utilizadas."""
        sources = []
        if context.get("has_repo") and repo_meta:
            sources.append(Source(
                type="repository",
                description=f"GitHub: {repo_meta.get('full_name', 'Repo')}",
                reliability=1.0,
                url=repo_meta.get("html_url"),
                timestamp=datetime.now().isoformat()
            ))
        if context.get("has_file"):
             sources.append(Source(
                type="file",
                description="Archivos locales subidos por usuario",
                reliability=1.0,
                timestamp=datetime.now().isoformat()
            ))
        return sources