# elrs_core/framework.py
from typing import Dict, Any, List, Optional
import traceback

from elrs_core.analyzer import EpistemicAnalyzer
from elrs_core.gap_detector import GapDetectionModule
from elrs_core.confidence_engine import ConfidenceEngine
from elrs_core.compensation_generator import CompensationStrategyGenerator
from elrs_core.response_builder import (
    ResponseBuilder, AnalysisResults, ResponseContext, 
    UserProfile, EpistemicProfile, ConfidenceSummary
)
from elrs_core.elrs_models import EpistemicStatus, KnowledgeGap, GapType, CompensationStrategy, Source

class ELRSFramework:
    """
    Framework principal del Sistema de Razonamiento Epistémicamente Limitado (ELRS).
    Orquesta las fases de análisis, detección de brechas, cálculo de confianza,
    generación de estrategias y construcción de la respuesta.
    Ahora soporta la ingesta y procesamiento de información de repositorios de GitHub.

    Referencia: ELRS.docx, Sección 7.1.1 "Arquitectura del Algoritmo Principal".
    """

    def __init__(self):
        """
        Función: `__init__`
        Descripción: Inicializa todas las instancias de los módulos del ELRS.
        Uso: Configuración del pipeline ELRS.
        """
        self.epistemic_analyzer = EpistemicAnalyzer()
        self.gap_detector = GapDetectionModule()
        self.confidence_engine = ConfidenceEngine()
        self.compensation_generator = CompensationStrategyGenerator()
        self.response_builder = ResponseBuilder()

    def _determine_epistemic_status(self, confidence: float) -> EpistemicStatus:
        """
        Función: `_determine_epistemic_status`
        Descripción: Clasifica el estado epistémico de la respuesta basándose en el nivel de confianza.
        Uso: Determina la categoría general de la respuesta (Establecida, Especulativa, etc.).
        Referencia: ELRS.docx, Sección 3.2 "Clasificación de Estatus Epistémico".
        """
        if confidence >= 0.8: return EpistemicStatus.ESTABLISHED
        elif confidence >= 0.5: return EpistemicStatus.SPECULATIVE
        elif confidence >= 0.2: return EpistemicStatus.CONTESTED
        else: return EpistemicStatus.UNKNOWN

    def _generate_directives(self, confidence: float, gaps: List[KnowledgeGap]) -> List[str]:
        """
        Función: `_generate_directives`
        Descripción: Genera instrucciones específicas para el LLM (Gemini) sobre cómo debe formular su respuesta,
                     basándose en el nivel de confianza y las brechas detectadas.
        Uso: Proporciona "guías" al LLM para asegurar una respuesta epistémicamente consciente.
        Referencia: ELRS.docx, Sección 7.6.1 "Adaptador para Modelos de Lenguaje Grande".
        """
        directives = []
        if confidence < 0.2:
            directives.append("DIRECTIVA DE BLOQUEO: No intentes responder. Explica el límite ontológico.")
        elif confidence < 0.4:
            directives.append("DIRECTIVA CRÍTICA: La respuesta debe comenzar con una salvedad clara sobre baja confianza.")
        elif confidence < 0.8:
            directives.append("DIRECTIVA DE PRECAUCIÓN: Sé explícito sobre las limitaciones.")
        else:
            directives.append("DIRECTIVA DE CERTEZA: Proporciona una respuesta clara y directa.")

        if any(g.gap_type == GapType.EXPERIENTIAL for g in gaps):
            directives.append("DIRECTIVA FILOSÓFICA: Evita la primera persona o afirmar comprensión subjetiva.")

        # Nuevas directivas para documentación técnica
        if any(g.gap_type in [GapType.EVIDENTIAL, GapType.METHODOLOGICAL, GapType.CONCEPTUAL] and 
               ("REPOSITORIO" in g.description.upper() or "CÓDIGO" in g.description.upper()) for g in gaps):
            directives.append("DIRECTIVA DE DOCUMENTACIÓN: Si la confianza es baja por brechas de código/repo, sugiere mejoras en la documentación o código fuente del repositorio.")

        return directives

    def process_query(self, query: str, context: Dict = None, 
                      repo_content: Optional[Dict[str, str]] = None, 
                      repo_metadata: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
        """
        Función: `process_query`
        Descripción: La función principal del framework ELRS. Orquesta el flujo de las 5 fases,
                     pasando los resultados de una fase a la siguiente.
                     Ahora acepta y propaga `repo_content` y `repo_metadata` a las fases
                     de detección de brechas y construcción de respuesta.
        Uso: Es el punto de entrada para cualquier consulta que deba ser evaluada por el ELRS.
        Referencia: ELRS.docx, Sección 7.1 "Algoritmo Principal ELRS".

        Args:
            query (str): La consulta original del usuario.
            context (Dict, optional): Contexto adicional. Defaults a None.
            repo_content (Optional[Dict[str, str]], optional): Contenido de los archivos del repositorio. Defaults a None.
            repo_metadata (Optional[Dict[str, Any]], optional): Metadatos del repositorio (ej. descripción, estrellas). Defaults a None.

        Returns:
            Dict[str, Any]: Un diccionario con los metadatos ELRS y las directivas para el LLM.
                            Incluye `technical_documentation` si se generó.
        """
        context = context or {}
        try:
            # 1. Análisis Epistémico (Fase 1)
            # El analyzer no necesita directamente el repo_content, pero sí el contexto general
            # `raw_analysis` es un diccionario con scores como 'verifiability_score', 'consensus_level', etc.
            raw_analysis = self.epistemic_analyzer.analyze_claim(query, context)

            # 2. Detección de Brechas (Fase 2)
            # ¡Aquí pasamos el contenido y metadatos del repositorio para análisis de código/estructura!
            gaps = self.gap_detector.detect_gaps(query, raw_analysis, context, 
                                                repo_content=repo_content, 
                                                repo_metadata=repo_metadata)

            # 3. Cálculo de Confianza (Fase 3)
            confidence_val = self.confidence_engine.calculate_confidence(raw_analysis, gaps, query)

            # 4. Determinación del Estatus Epistémico
            epistemic_status = self._determine_epistemic_status(confidence_val)

            # 5. Generación de Estrategias Compensatorias (Fase 4)
            strategies = self.compensation_generator.generate_strategies(gaps, context)

            # --- CONSTRUCCIÓN DEL OBJETO AnalysisResults para el ResponseBuilder ---
            # Este objeto encapsula todos los resultados intermedios.
            profile = EpistemicProfile(
                # Estos campos se poblarán con datos de `raw_analysis`
                # Por simplicidad, se mapean directamente desde el diccionario `raw_analysis`
                # Si `EpistemicProfile` tuviera más campos, se deberían extraer aquí.
                methodological_quality=raw_analysis.get('methodological_quality', 0.0),
                # ... otros campos del perfil ...
            )

            # Añadir metadatos del repositorio al perfil epistémico si están disponibles
            if repo_metadata:
                owner, name = None, None
                if repo_metadata.get('owner') and repo_metadata['owner'].get('login'):
                    owner = repo_metadata['owner']['login']
                if repo_metadata.get('name'):
                    name = repo_metadata['name']

                profile.repo_owner = owner
                profile.repo_name = name
                profile.repo_description = repo_metadata.get('description', 'No disponible')
                # Añadir otros metadatos relevantes del repo al perfil
                profile.repo_html_url = repo_metadata.get('html_url')
                profile.repo_stargazers_count = repo_metadata.get('stargazers_count', 0)
                profile.repo_updated_at = repo_metadata.get('updated_at')


            conf_summary = ConfidenceSummary(value=confidence_val, components=raw_analysis)

            analysis_results = AnalysisResults(
                query=query,
                epistemic_profile=profile,
                gaps=gaps,
                confidence=conf_summary,
                strategies=strategies,
                epistemic_status=epistemic_status,
                repo_content=repo_content,      # ¡Pasamos el contenido del repo!
                repo_metadata=repo_metadata     # ¡Pasamos los metadatos del repo!
            )

            response_context = ResponseContext(
                user_profile=UserProfile(level=context.get('user_level', 'general')),
                domain=context.get('domain', 'general'),
                communication_style=context.get('communication_style', 'neutral')
            )

            # 6. Construcción de Respuesta (Fase 5)
            # Este objeto `full_response_obj` contendrá `technical_documentation` si aplica
            full_response_obj = self.response_builder.build_response(query, analysis_results, response_context)

            # 7. Generar Directivas para el LLM
            directives = self._generate_directives(confidence_val, gaps)

            # Devolvemos un diccionario con los metadatos y la documentación técnica si existe
            return {
                'query': query,
                'confidence': confidence_val,
                'epistemic_status': epistemic_status.value,
                'identified_gaps': [g.description for g in gaps],
                'compensation_strategies': [s.description for s in strategies], # Devolver descripciones
                'directives': directives,
                'repo_owner': profile.repo_owner, # Añadido para el adaptador
                'repo_name': profile.repo_name,   # Añadido para el adaptador
                'technical_documentation': full_response_obj.technical_documentation # La documentación generada
            }

        except Exception as e:
            print(f"!!! ERROR CRÍTICO EN ELRS ENGINE !!!: {str(e)}")
            traceback.print_exc() # Imprime el stack trace completo para depuración
            return {
                'query': query,
                'confidence': 0.0,
                'epistemic_status': 'ERROR_ELRS', # Estatus de error específico
                'identified_gaps': [f"Error interno del ELRS: {str(e)}"],
                'directives': ["Fallo técnico: El sistema de razonamiento encontró un error interno. Intenta reformular tu consulta o proporciona más contexto."],
                'compensation_strategies': [],
                'repo_owner': None,
                'repo_name': None,
                'technical_documentation': None
            }
