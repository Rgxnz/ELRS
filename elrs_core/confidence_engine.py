# elrs_core/confidence_engine.py
import math
from typing import List, Dict
from elrs_core.elrs_models import KnowledgeGap, GapType, EpistemicProfile, ConfidenceSummary
from elrs_core.constants import (
    GAP_WEIGHT_EXPERIENTIAL, GAP_WEIGHT_OTHER, GAP_WEIGHT_TEMPORAL, 
    GAP_WEIGHT_CODE_QUALITY, GAP_WEIGHT_REPO_STRUCTURE, # Nuevos pesos
    DOMAIN_WEIGHTS, DOMAIN_KEYWORDS,
    CONFIDENCE_THRESHOLD_HIGH, CONFIDENCE_THRESHOLD_MEDIUM, CONFIDENCE_THRESHOLD_LOW # Umbrales
)

class ConfidenceEngine:
    """
    Fase 3: Motor de Cálculo de Confianza Epistémica.
    Calcula una métrica de confianza calibrada, ajustada por la calidad del análisis
    epistémico inicial y penalizada por el impacto de las brechas detectadas.
    La calibración es dinámica, adaptándose al dominio de la consulta.

    Referencia: ELRS.docx, Sección 7.1.4 "Fase 3: Cálculo de Confianza Avanzado" y 3.1 "Cálculo de Confianza Epistémica - Profundización".
    """

    def _detect_domain(self, query: str) -> str:
        """
        Función: `_detect_domain`
        Descripción: Heurística simple para detectar el dominio de la consulta basándose en palabras clave.
        Uso: Utilizada por `calculate_confidence` para obtener un factor de exigencia específico del dominio.
        """
        query_lower = query.lower()
        for domain, keywords in DOMAIN_KEYWORDS.items():
            if any(k in query_lower for k in keywords):
                return domain
        return 'general' # Dominio por defecto si no se detecta nada específico

    def _sigmoid_dynamic(self, x: float, domain_factor: float) -> float:
        """
        Función: `_sigmoid_dynamic`
        Descripción: Implementa una función sigmoide para calibrar el score base de confianza.
                     El punto medio de la sigmoide (`x0`) se ajusta dinámicamente
                     mediante `domain_factor`, haciendo que algunos dominios requieran
                     un `raw_score` más alto para alcanzar la misma confianza.
        Uso: Aplica una transformación no lineal al `raw_score` de verificabilidad.
        Referencia: ELRS.docx, Sección 3.1.3 "Algoritmo de Cálculo Completo" (parte de "Aplicar límites y ajustes finales").
        """
        # Ajustamos el punto medio (x0) según el dominio.
        # Un domain_factor de 1.2 (ej. 'tech') hará x0=0.6, requiriendo un score base más alto.
        # Un domain_factor de 0.8 (ej. 'general' si ajustáramos) haría x0=0.4.
        dynamic_k = 10 * domain_factor 
        dynamic_k = max(5, min(20, dynamic_k)) # Asegurar límites razonables para k

        x0 = 0.5 * domain_factor 
        x0 = max(0.3, min(0.7, x0)) 

        return 1 / (1 + math.exp(-dynamic_k * (x - x0))) # Usar dynamic_k

    def _calculate_gap_penalty(self, gaps: List[KnowledgeGap]) -> float:
        """
        Función: `_calculate_gap_penalty`
        Descripción: Calcula un factor de penalización multiplicativo (entre 0.0 y 1.0)
                     basado en la severidad y el tipo de las brechas identificadas.
                     Las brechas más críticas o de ciertos tipos (ej. `EXPERIENTIAL`)
                     aplican una penalización mayor.
        Uso: Reduce la confianza calibrada por el impacto de las brechas.
        Referencia: ELRS.docx, Sección 3.1.2 "D. Impacto de Brechas" y 4.2 "Interacción con Confianza".
        """
        penalty_factor = 1.0 # Empezamos sin penalización

        for g in gaps:
            weight = GAP_WEIGHT_OTHER # Peso por defecto para tipos no especificados

            # Asignar pesos específicos por tipo de brecha
            if g.gap_type == GapType.EXPERIENTIAL:
                weight = GAP_WEIGHT_EXPERIENTIAL
            elif g.gap_type == GapType.TEMPORAL:
                weight = GAP_WEIGHT_TEMPORAL
            elif g.gap_type == GapType.METHODOLOGICAL and "CÓDIGO" in g.description.upper():
                weight = GAP_WEIGHT_CODE_QUALITY # Brechas de calidad de código
            elif g.gap_type == GapType.EVIDENTIAL and "REPOSITORIO" in g.description.upper():
                weight = GAP_WEIGHT_REPO_STRUCTURE # Brechas de estructura de repositorio

            # El impacto de una brecha se calcula como su severidad ponderada.
            # Multiplicamos el factor de penalización actual por (1 - impacto de esta brecha).
            # Esto asegura que múltiples brechas tengan un efecto acumulativo (multiplicativo).
            impact_of_this_gap = g.severity * weight
            penalty_factor *= (1.0 - impact_of_this_gap)

        return max(0.01, penalty_factor) # Asegurar un suelo mínimo del 1% de confianza

    def calculate_confidence(self, analysis: Dict, gaps: List[KnowledgeGap], query: str = "") -> float:
        """
        Función: `calculate_confidence`
        Descripción: La función maestra que calcula la confianza epistémica final.
                     Combina el score de verificabilidad del `EpistemicAnalyzer`,
                     lo calibra con una función sigmoide dinámica basada en el dominio
                     y aplica una penalización multiplicativa por las brechas detectadas.
        Uso: Invocada por el `ELRSFramework` para la Fase 3.
        Referencia: ELRS.docx, Sección 3.1.3 "Algoritmo de Cálculo Completo".

        Args:
            analysis (Dict): El resultado del `EpistemicAnalyzer` (Fase 1).
            gaps (List[KnowledgeGap]): La lista de brechas detectadas (Fase 2).
            query (str): La consulta original del usuario (para detección de dominio).

        Returns:
            float: El valor de confianza epistémica, entre 0.0 y 1.0.
        """
        # 1. Score Base de Evidencia (0-1) desde el analyzer
        # `verifiability_score` es el proxy principal de "Evidencia Base"
        raw_score = analysis.get('verifiability_score', 0.5)

        # 2. Detección de Dominio y Factor de Exigencia
        domain = self._detect_domain(query)
        domain_factor = DOMAIN_WEIGHTS.get(domain, 1.0)

        # 3. Calibración Sigmoide Dinámica
        # Transforma el score lineal en una confianza más "humana" y ajustada al dominio.
        calibrated_base = self._sigmoid_dynamic(raw_score, domain_factor)

        # 4. Penalización Multiplicativa por Brechas
        # Reduce la confianza de forma significativa si hay brechas importantes.
        gap_penalty = self._calculate_gap_penalty(gaps)

        # La confianza final es el producto de la base calibrada y la penalización.
        final_confidence = calibrated_base * gap_penalty

        return round(max(0.0, min(1.0, final_confidence)), 2) # Asegurar límites y redondear