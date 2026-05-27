# elrs_core/compensation_generator.py
from typing import List, Dict, Any
from elrs_core.elrs_models import KnowledgeGap, CompensationStrategy, GapType, ResolutionStrategy, GapImpact

class CompensationStrategyGenerator:
    """
    Fase 4: Generador de Estrategias Compensatorias.
    Propone acciones para mitigar el impacto de las brechas de conocimiento detectadas.
    Prioriza estrategias de alto impacto y bajo coste (Quick Wins) y ahora incluye
    estrategias específicas para brechas de repositorio/código y otras nuevas tipologías.

    Referencia: ELRS.docx, Sección 7.1.5 "Fase 4: Generación de Compensaciones Estratégicas" y 6.1 "Framework de Estrategias Compensatorias".
    """

    def __init__(self):
        """
        Función: `__init__`
        Descripción: Inicializa el `CompensationStrategyGenerator` cargando una base de datos
                     interna de estrategias predefinidas, categorizadas por `GapType`.
        Uso: Configuración inicial del módulo.
        """
        # Base de datos de estrategias por tipo de brecha
        # Los 'strategy_type' deben coincidir con los definidos en elrs_models.py
        self.strategies_db = {
            GapType.EVIDENTIAL: [
                CompensationStrategy(
                    strategy_type="data_request",
                    description="Solicitar información adicional al usuario (ej. métricas, contexto, logs de error).",
                    implementation_steps=["Pedir datos numéricos o descripciones detalladas", "Solicitar logs o screenshots"],
                    expected_effectiveness=0.9,
                    cost_level="low" 
                ),
                CompensationStrategy(
                    strategy_type="research",
                    description="Realizar investigación externa (web, bases de datos científicas) para obtener evidencia.",
                    implementation_steps=["Búsqueda web avanzada", "Consulta de bases de datos especializadas", "Revisión de literatura"],
                    expected_effectiveness=0.8,
                    cost_level="medium"
                ),
                CompensationStrategy(
                    strategy_type="documentation_creation", 
                    description="Crear documentación faltante (ej. README, LICENCIA, diagramas de arquitectura).",
                    implementation_steps=["Redactar sección de README", "Añadir archivo de LICENCIA", "Elaborar diagramas"],
                    expected_effectiveness=0.7,
                    cost_level="low"
                )
            ],
            GapType.TEMPORAL: [
                CompensationStrategy(
                    strategy_type="forecasting",
                    description="Aplicar modelos de proyección basados en datos históricos (si disponibles) para estimar el futuro.",
                    implementation_steps=["Análisis de series temporales", "Modelos predictivos"],
                    expected_effectiveness=0.6,
                    cost_level="medium"
                ),
                CompensationStrategy(
                    strategy_type="scenario_planning",
                    description="Plantear escenarios hipotéticos (Best/Worst case) para evaluar futuros posibles y sus implicaciones.",
                    implementation_steps=["Definir variables clave", "Modelar impacto en diferentes escenarios"],
                    expected_effectiveness=0.8,
                    cost_level="low"
                ),
                CompensationStrategy(
                    strategy_type="timestamp_validation",
                    description="Validar la actualidad de la información consultando fuentes con marcas de tiempo recientes.",
                    implementation_steps=["Verificar fechas de publicación", "Buscar actualizaciones recientes"],
                    expected_effectiveness=0.7,
                    cost_level="low"
                )
            ],
            GapType.EXPERIENTIAL: [
                CompensationStrategy(
                    strategy_type="explanation",
                    description="Explicar la limitación ontológica de la IA para comprender la experiencia subjetiva humana.",
                    implementation_steps=["Clarificar la naturaleza de la IA y sus límites de percepción", "Ofrecer analogías o correlatos objetivos"],
                    expected_effectiveness=1.0, # Siempre efectiva para comunicar el límite
                    cost_level="low"
                ),
                CompensationStrategy(
                    strategy_type="testimonial_analysis",
                    description="Analizar testimonios, narrativas o estudios fenomenológicos de humanos.",
                    implementation_steps=["Recopilar testimonios de primera persona", "Analizar estudios cualitativos"],
                    expected_effectiveness=0.7,
                    cost_level="medium"
                )
            ],
            GapType.METHODOLOGICAL: [
                CompensationStrategy(
                    strategy_type="code_review", 
                    description="Realizar una revisión de código para mejorar su calidad, claridad y adherencia a estándares.",
                    implementation_steps=["Refactorizar código complejo", "Añadir comentarios y documentación interna", "Optimizar lógica de negocio"],
                    expected_effectiveness=0.7,
                    cost_level="high"
                ),
                CompensationStrategy(
                    strategy_type="dependency_check", 
                    description="Analizar y actualizar las dependencias del proyecto para asegurar seguridad y compatibilidad.",
                    implementation_steps=["Auditar librerías y frameworks", "Actualizar a versiones estables y seguras", "Resolver conflictos de dependencias"],
                    expected_effectiveness=0.8,
                    cost_level="medium"
                ),
                CompensationStrategy(
                    strategy_type="test_implementation", 
                    description="Implementar tests unitarios, de integración y/o end-to-end para el código.",
                    implementation_steps=["Escribir tests que cubran la funcionalidad", "Configurar pipelines CI/CD para ejecución automática de tests"],
                    expected_effectiveness=0.85,
                    cost_level="high"
                ),
                CompensationStrategy(
                    strategy_type="expert_consultation",
                    description="Consultar a expertos humanos en el dominio para validar metodologías o resolver ambigüedades.",
                    implementation_steps=["Contactar especialistas", "Realizar entrevistas o paneles de expertos"],
                    expected_effectiveness=0.9,
                    cost_level="high"
                )
            ],
            GapType.CONCEPTUAL: [
                CompensationStrategy(
                    strategy_type="conceptual_clarification", 
                    description="Clarificar conceptos ambiguos, mal definidos o faltantes en la descripción del proyecto/dominio.",
                    implementation_steps=["Definir términos clave y acrónimos", "Mejorar la descripción del README o la documentación del repositorio"],
                    expected_effectiveness=0.9,
                    cost_level="low"
                ),
                CompensationStrategy(
                    strategy_type="ontology_alignment",
                    description="Alinear conceptos con ontologías o taxonomías estándar del dominio.",
                    implementation_steps=["Mapear términos a ontologías existentes", "Crear glosario de términos"],
                    expected_effectiveness=0.8,
                    cost_level="medium"
                )
            ]
        }

    def _get_cost_score(self, cost_level: str) -> float:
        """
        Función: `_get_cost_score`
        Descripción: Convierte una cadena de nivel de coste (`'low'`, `'medium'`, etc.)
                     a una puntuación numérica para facilitar el ranking. Un coste menor
                     resulta en un score numérico más bajo.
        Uso: Interno para el algoritmo de selección de estrategias.
        """
        mapping = {'low': 1, 'medium': 2, 'high': 3, 'very_high': 4}
        return mapping.get(cost_level, 2) # Por defecto, coste 'medium' si no se reconoce

    def generate_strategies(self, gaps: List[KnowledgeGap], context: Dict = None) -> List[CompensationStrategy]:
        """
        Función: `generate_strategies`
        Descripción: Genera una lista de estrategias compensatorias óptimas para un conjunto de brechas.
                     Aplica un algoritmo de selección que prioriza la efectividad en relación al coste.
                     Evita sugerir estrategias duplicadas.
        Uso: Invocada por el `ELRSFramework` para la Fase 4.
        Referencia: ELRS.docx, Sección 6.1 "Algoritmo de Selección de Estrategias".

        Args:
            gaps (List[KnowledgeGap]): Lista de brechas de conocimiento detectadas.
            context (Dict, optional): Contexto adicional para la generación de estrategias.

        Returns:
            List[CompensationStrategy]: Lista de estrategias de compensación seleccionadas.
        """
        selected_strategies = []

        # Usamos un set para evitar duplicados si múltiples brechas sugieren la misma estrategia
        unique_strategies_descriptions = set() 

        for gap in gaps:
            if gap.gap_type in self.strategies_db:
                candidates = self.strategies_db[gap.gap_type]

                # ALGORITMO DE SELECCIÓN: Maximizar (Efectividad / Coste)
                # Ordena para que las estrategias más baratas y efectivas salgan primero.
                # Se utiliza el inverso del _get_cost_score para que un coste más bajo resulte en un valor más alto en el ranking.
                ranked_candidates = sorted(
                    candidates, 
                    key=lambda x: x.expected_effectiveness / self._get_cost_score(x.cost_level),
                    reverse=True # Queremos los más efectivos/menos costosos primero
                )

                # Seleccionamos la mejor estrategia para esta brecha
                if ranked_candidates:
                    best_strategy = ranked_candidates[0]
                    # Solo añadimos si no es una descripción de estrategia ya seleccionada
                    if best_strategy.description not in unique_strategies_descriptions:
                        selected_strategies.append(best_strategy)
                        unique_strategies_descriptions.add(best_strategy.description)

        return selected_strategies