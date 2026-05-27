# elrs_core/response_builder.py
"""
Módulo: Response Builder (Fase 5 del Framework ELRS)
Descripción: Responsable de ensamblar, formatear y validar la respuesta final 
que se entregará al usuario o sistema cliente.

Este módulo actúa como la capa de presentación del sistema epistémico, asegurando
que la complejidad interna (brechas, confianza, estrategias) se traduzca en
un formato consumible y útil para el usuario final.
"""

from typing import Dict, List, Any, Optional, Union
from dataclasses import dataclass, field, asdict
from datetime import datetime
import hashlib
import json
import logging
import textwrap

# Importamos TODOS los modelos desde el archivo central de definiciones
# Esto asegura que compartimos la misma estructura de datos que el analyzer.py
from elrs_core.elrs_models import (
    KnowledgeGap, 
    EpistemicStatus, 
    GapType, 
    CompensationStrategy, 
    Source,
    ConfidenceSummary,
    EpistemicProfile,
    ELRSResponse,
    ResponseContent,
    ValidationStatus,
    Visualization
)

# Configuración de Logging para trazabilidad
logger = logging.getLogger(__name__)

# =============================================================================
# ESTRUCTURAS DE DATOS INTERNAS (CONTEXTO DE CONSTRUCCIÓN)
# =============================================================================

@dataclass
class AnalysisResults:
    """
    Contenedor de transferencia de datos (DTO) para pasar los resultados 
    crudos del EpistemicAnalyzer al ResponseBuilder.
    """
    query: str
    epistemic_profile: EpistemicProfile
    gaps: List[KnowledgeGap]
    confidence: ConfidenceSummary
    strategies: List[CompensationStrategy]
    directives: List[str]
    technical_documentation: Optional[str] = None
    sources_used: List[Source] = field(default_factory=list)

@dataclass
class ResponseContext:
    """
    Define el contexto en el que se generará la respuesta para adaptarla
    a la audiencia o formato específico.
    """
    domain: str = "general"
    user_level: str = "expert"  # Niveles: 'novice', 'intermediate', 'expert'
    constraints: List[str] = field(default_factory=list)
    format_preference: str = "markdown" # Opciones: 'markdown', 'json', 'html', 'plain'
    include_metadata: bool = True
    max_length: Optional[int] = None
    show_sources: bool = True

@dataclass
class UserProfile:
    """Perfil del usuario para personalización avanzada (futuro)."""
    id: str
    preferences: Dict[str, Any] = field(default_factory=dict)
    history_summary: str = ""

# =============================================================================
# CLASE PRINCIPAL: RESPONSE BUILDER
# =============================================================================

class ResponseBuilder:
    """
    Fase 5: Constructor de Respuesta (ELRS).
    
    Esta clase toma los resultados analíticos crudos y los transforma en un objeto
    de respuesta final (ELRSResponse) coherente, validado y formateado.
    
    Responsabilidades:
    1. Selección de plantilla según estatus epistémico.
    2. Generación de texto estructurado (Markdown/JSON).
    3. Validación de integridad (Coherencia Tono-Confianza).
    4. Inyección de documentación técnica generada.
    5. Serialización de metadatos y fuentes.
    """

    def __init__(self):
        self.version = "2.5.1-full"
        self._initialize_templates()
        logger.info(f"ResponseBuilder v{self.version} inicializado.")

    def _initialize_templates(self):
        """
        Define las plantillas de texto para las diferentes secciones de la respuesta.
        Permite una fácil localización o modificación del tono del sistema.
        """
        self.templates = {
            "header": "## 🧠 Análisis Epistémico ELRS\n",
            "warning_critical": "⚠️ **ADVERTENCIA CRÍTICA**: {message}\n",
            "warning_medium": "🔸 **Nota**: {message}\n",
            "gap_item": "- **{type}**: {description} (Impacto: {impact})\n",
            "strategy_item": "   * 🛠️ *Sugerencia*: {description}\n",
            "tech_doc_header": "\n---\n### 📘 Documentación Técnica Generada\n",
            "repo_info": "\n**Contexto del Repositorio**:\n- Proyecto: `{owner}/{name}`\n- Descripción: *{desc}*\n- Última Act.: {updated}\n",
            "sources_header": "\n#### 📚 Fuentes y Referencias\n",
            "footer": "\n---\n*Generado por ELRS Engine v{version} | {timestamp}*"
        }

    def build_response(
        self, 
        results: AnalysisResults, 
        context: ResponseContext = None
    ) -> ELRSResponse:
        """
        Método maestro para construir el objeto ELRSResponse final.
        Orquesta todo el proceso de generación y validación.
        
        Args:
            results: Los resultados crudos del análisis.
            context: Contexto de adaptación (opcional).
            
        Returns:
            ELRSResponse: Objeto listo para ser enviado al cliente.
        """
        # 0. Inicialización de contexto por defecto si no existe
        if context is None:
            context = ResponseContext()

        logger.info(f"Iniciando construcción de respuesta. Query: '{results.query[:50]}...'")

        # 1. Selección de Estrategia de Formato
        #    Dependiendo de la preferencia, generamos MD o JSON
        if context.format_preference == "json":
            main_text = self._generate_json_summary(results)
            fmt = "json"
        else:
            main_text = self._generate_markdown_summary(results, context)
            fmt = "markdown"

        # Crear objeto de contenido
        content_obj = ResponseContent(text=main_text, format=fmt)

        # 2. Validación de Consistencia Interna
        #    Verifica que no haya contradicciones entre la confianza numérica y el texto generado.
        validation = self._validate_response_consistency(content_obj, results)
        
        if not validation.passes:
            logger.warning(f"Validación de consistencia fallida: {validation.issues}")
            # Podríamos inyectar advertencias automáticas aquí si fuera necesario
            if results.confidence.value < 0.3:
                 content_obj.text += "\n\n⚠️ *Nota del Sistema: Se detectaron inconsistencias en la confianza del análisis.*"

        # 3. Construcción de Metadatos Epistémicos (Serialización Segura)
        #    Convertimos el Dataclass EpistemicProfile a diccionario para la API
        try:
            # Usamos asdict para una conversión limpia y recursiva
            profile_dict = asdict(results.epistemic_profile)
        except Exception as e:
            logger.error(f"Error serializando EpistemicProfile: {e}. Usando fallback __dict__.")
            profile_dict = results.epistemic_profile.__dict__

        epistemic_meta = {
            "profile": profile_dict,
            "validation_passed": validation.passes,
            "validation_issues": validation.issues,
            "adaptation_metrics": self._record_context_adaptation(context),
            "builder_version": self.version,
            "generated_at": datetime.now().isoformat()
        }

        # 4. Procesamiento Final de Documentación Técnica
        #    Asegura formato de código correcto
        final_tech_doc = self._process_technical_documentation(results.technical_documentation)

        # 5. Generación de ID Único de Respuesta
        response_id = hashlib.md5(f"{results.query}{datetime.now().timestamp()}".encode()).hexdigest()
        
        # 6. Ensamblaje Final
        response = ELRSResponse(
            id=response_id,
            query=results.query,
            timestamp=datetime.now(),
            main_content=content_obj,
            epistemic_metadata=epistemic_meta,
            confidence_summary=results.confidence,
            gap_analysis=results.gaps,
            compensation_strategies=results.strategies,
            sources=results.sources_used, 
            technical_documentation=final_tech_doc,
            epistemic_profile=results.epistemic_profile, # Pasamos el objeto original
            validation_status=validation,
            visualizations=[] # Espacio reservado para futuras visualizaciones
        )
        
        logger.info(f"Respuesta {response_id} construida exitosamente.")
        return response

    # =========================================================================
    # GENERADORES DE CONTENIDO (LOGICA DE NEGOCIO)
    # =========================================================================

    def _generate_markdown_summary(self, results: AnalysisResults, context: ResponseContext) -> str:
        """
        Genera el cuerpo de la respuesta en formato Markdown enriquecido.
        Estructura la información jerárquicamente.
        """
        parts = []

        # A. Encabezado de Estatus (Semáforo)
        parts.append(self._format_status_header(results.confidence))

        # B. Contexto del Repositorio (Si existe)
        #    CORRECCIÓN CRÍTICA: Acceso seguro a atributos del Dataclass (sin .get)
        if results.epistemic_profile:
            # Usamos getattr para seguridad extra, aunque el punto directo .repo_name funcionaría
            repo_name = getattr(results.epistemic_profile, 'repo_name', None)
            repo_owner = getattr(results.epistemic_profile, 'repo_owner', None)
            
            if repo_name and repo_owner:
                desc = getattr(results.epistemic_profile, 'repo_description', "Sin descripción disponible")
                updated = getattr(results.epistemic_profile, 'repo_updated_at', "Desconocido")
                
                parts.append(self.templates["repo_info"].format(
                    owner=repo_owner, 
                    name=repo_name, 
                    desc=desc,
                    updated=updated
                ))

        # C. Análisis de Brechas (Gap Analysis)
        if results.gaps:
            parts.append(self._format_gap_section(results.gaps))
        else:
            parts.append("\n✅ **Análisis Robusto**: No se detectaron brechas significativas de conocimiento.\n")

        # D. Directivas y Estrategias (Actionable Insights)
        if results.strategies or results.directives:
            parts.append(self._format_directives_section(results.directives, results.strategies))

        # E. Fuentes y Trazabilidad (RECUPERADO)
        if context.show_sources and results.sources_used:
            parts.append(self._format_sources_section(results.sources_used))

        # F. Documentación Técnica (Referencia)
        if results.technical_documentation:
            parts.append(f"\n> 📘 **Nota**: Se ha generado documentación técnica detallada al final de la respuesta.\n")
            
        # G. Footer (Solo si se solicita metadata)
        if context.include_metadata:
             parts.append(self._format_metadata_footer())

        return "\n".join(parts)

    def _format_status_header(self, confidence: ConfidenceSummary) -> str:
        """
        Crea el encabezado visual con semáforos, barras de progreso e indicadores de confianza.
        """
        status_enum = self._determine_status_enum(confidence.value)
        
        status_map = {
            EpistemicStatus.ESTABLISHED: ("🟢", "Conocimiento Establecido"),
            EpistemicStatus.SPECULATIVE: ("🟡", "Hipótesis Especulativa"),
            EpistemicStatus.CONTESTED: ("🟠", "Información Disputada"),
            EpistemicStatus.UNKNOWN: ("🔴", "Información Insuficiente"),
            EpistemicStatus.ERROR_ELRS: ("❌", "Error de Análisis")
        }
        
        icon, label = status_map.get(status_enum, ("⚪", "Desconocido"))
        
        # Generar Barra de progreso ASCII
        bar_len = 20
        filled = int(confidence.value * bar_len)
        bar = "█" * filled + "░" * (bar_len - filled)
        
        header = f"### {icon} Estatus Epistémico: {label}\n"
        header += f"**Confianza:** `{bar}` {confidence.value:.1%} ({confidence.value:.2f}/1.0)\n"
        
        if confidence.rationale:
            header += f"\n_{confidence.rationale}_\n"
            
        return header

    def _format_gap_section(self, gaps: List[KnowledgeGap]) -> str:
        """
        Formatea la lista de brechas agrupándolas por severidad e impacto.
        """
        section = "\n#### 🕵️ Detectadas Brechas de Conocimiento\n"
        
        # Agrupar por severidad
        critical = [g for g in gaps if g.severity >= 0.7]
        high = [g for g in gaps if 0.4 <= g.severity < 0.7]
        low = [g for g in gaps if g.severity < 0.4]
        
        if critical:
            section += "\n**🔴 CRÍTICAS (Bloqueantes):**\n"
            for gap in critical:
                # Usamos atributos directos del Dataclass
                section += self.templates["gap_item"].format(
                    type=gap.gap_type.value.upper(),
                    description=gap.description,
                    impact=gap.impact
                )
        
        if high:
            section += "\n**🟠 IMPORTANTES (Requieren atención):**\n"
            for gap in high:
                section += f"- {gap.description}\n"

        if low:
            section += "\n**🟢 MENORES (Observaciones):**\n"
            for gap in low:
                section += f"- *{gap.description}*\n"
                
        return section

    def _format_directives_section(self, directives: List[str], strategies: List[CompensationStrategy]) -> str:
        """
        Formatea las instrucciones y estrategias de mitigación.
        """
        section = "\n#### 🧭 Guía de Navegación y Mitigación\n"
        
        if directives:
            section += "**Directivas del Sistema:**\n"
            for d in directives:
                section += f"> **{d}**\n"
            section += "\n"
        
        if strategies:
            section += "**Estrategias Sugeridas:**\n"
            for i, s in enumerate(strategies, 1):
                section += f"{i}. **{s.strategy_type.title()}**: {s.description}\n"
                if s.implementation_steps:
                    for step in s.implementation_steps:
                        section += f"   - {step}\n"
                # Mostrar coste/efectividad si es relevante
                if s.expected_effectiveness > 0.0:
                    section += f"   - _Efectividad Esp.: {s.expected_effectiveness:.0%}_\n"
                        
        return section

    def _format_sources_section(self, sources: List[Source]) -> str:
        """
        Genera una lista de fuentes usadas para el análisis.
        RECUPERADO: Esta sección faltaba en la versión reducida.
        """
        section = self.templates["sources_header"]
        
        for idx, src in enumerate(sources, 1):
            reliability_icon = "⭐" if src.reliability > 0.8 else "⚠️" if src.reliability < 0.5 else "📝"
            
            section += f"{idx}. {reliability_icon} **{src.type.upper()}**: {src.description}"
            if src.url:
                section += f" ([Enlace]({src.url}))"
            if src.timestamp:
                section += f" _(Consultado: {src.timestamp})_"
            section += "\n"
            
        return section

    def _format_metadata_footer(self) -> str:
        """Genera el pie de página con información de versión."""
        return self.templates["footer"].format(
            version=self.version,
            timestamp=datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        )

    # =========================================================================
    # UTILIDADES Y PROCESAMIENTO
    # =========================================================================

    def _process_technical_documentation(self, raw_doc: Optional[str]) -> Optional[str]:
        """
        Limpia, formatea y encapsula la documentación técnica generada.
        Asegura que los bloques de código tengan la sintaxis correcta.
        """
        if not raw_doc:
            return None
            
        processed_doc = raw_doc.strip()
        
        # Detección heurística simple de código Python si no tiene etiquetas
        if "```" not in processed_doc:
            if "def " in processed_doc or "class " in processed_doc or "import " in processed_doc:
                processed_doc = f"```python\n{processed_doc}\n```"
            
        return f"{self.templates['tech_doc_header']}\n{processed_doc}"

    def _determine_status_enum(self, confidence_value: float) -> EpistemicStatus:
        """
        Convierte un valor numérico de confianza en un Enum de estatus.
        """
        if confidence_value >= 0.8: return EpistemicStatus.ESTABLISHED
        elif confidence_value >= 0.5: return EpistemicStatus.SPECULATIVE
        elif confidence_value >= 0.2: return EpistemicStatus.CONTESTED
        return EpistemicStatus.UNKNOWN

    def _validate_response_consistency(self, content: ResponseContent, results: AnalysisResults) -> ValidationStatus:
        """
        Valida que el contenido generado sea coherente con los metadatos epistémicos.
        Esto previene "alucinaciones de certeza" donde el modelo suena seguro pero la confianza es baja.
        """
        issues = []
        text_lower = content.text.lower()
        conf_val = results.confidence.value

        # Regla 1: Lenguaje asertivo con baja confianza
        assertive_terms = ["definitivamente", "seguro que", "confirmado", "obviamente", "sin duda", "garantizado"]
        if conf_val < 0.4:
            found_terms = [t for t in assertive_terms if t in text_lower]
            if found_terms:
                issues.append(f"Uso de términos asertivos {found_terms} con confianza baja ({conf_val:.2f}).")

        # Regla 2: Brechas críticas ignoradas en el texto
        # Acceso seguro a atributos del Dataclass
        critical_gaps = any(g.severity > 0.8 for g in results.gaps)
        if critical_gaps:
            warning_terms = ["limitación", "falta", "advertencia", "desconocido", "riesgo", "precaución"]
            if not any(term in text_lower for term in warning_terms):
                issues.append("Hay brechas críticas detectadas pero el texto no contiene advertencias explícitas.")

        # Regla 3: Verificación de contexto de repositorio
        # Acceso seguro a atributos del Dataclass
        if results.epistemic_profile and results.epistemic_profile.repo_name:
            context_terms = ["repositorio", "código", "archivo", "proyecto", results.epistemic_profile.repo_name.lower()]
            if not any(term in text_lower for term in context_terms):
                issues.append("Se analizó un repositorio pero no se menciona explícitamente en el resumen.")

        passes = len(issues) == 0
        return ValidationStatus(passes=passes, issues=issues)

    def _record_context_adaptation(self, context: ResponseContext) -> Dict[str, Any]:
        """
        Registra los parámetros usados para adaptar la respuesta.
        Útil para auditoría y depuración.
        """
        return {
            "domain_target": context.domain,
            "user_expertise": context.user_level,
            "constraints_applied_count": len(context.constraints),
            "output_format": context.format_preference,
            "max_length": context.max_length
        }

    def _generate_json_summary(self, results: AnalysisResults) -> str:
        """
        Genera una salida en formato JSON puro, ideal para integraciones API
        o cuando el frontend prefiere procesar los datos crudos.
        """
        # Intentamos obtener el nombre del repo de forma segura
        repo_name = getattr(results.epistemic_profile, 'repo_name', None) if results.epistemic_profile else None

        output = {
            "summary": {
                "query": results.query,
                "confidence_score": results.confidence.value,
                "confidence_rationale": results.confidence.rationale,
                "status": self._determine_status_enum(results.confidence.value).value,
                "gaps_count": len(results.gaps),
                "repository_context": repo_name
            },
            "directives": results.directives,
            "strategies": [
                {"type": s.strategy_type, "desc": s.description} 
                for s in results.strategies
            ],
            "gaps": [
                {"type": g.gap_type.value, "desc": g.description, "severity": g.severity}
                for g in results.gaps
            ],
            "sources": [asdict(s) for s in results.sources_used]
        }
        return json.dumps(output, indent=2, ensure_ascii=False)

# =============================================================================
# BLOQUE MAIN (TEST UNITARIO BÁSICO)
# =============================================================================
if __name__ == "__main__":
    # Prueba de inicialización
    try:
        builder = ResponseBuilder()
        print(f"✅ ResponseBuilder inicializado correctamente. Versión: {builder.version}")
        
        # Test rápido de formateo de estado
        test_conf = ConfidenceSummary(value=0.85, rationale="Test rationale")
        print(f"\nHeader Test:\n{builder._format_status_header(test_conf)}")
        
    except Exception as e:
        print(f"❌ Error inicializando ResponseBuilder: {e}")