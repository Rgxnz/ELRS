# elrs_core/gap_detector.py
from elrs_core.elrs_models import KnowledgeGap, GapType, EpistemicProfile, ResolutionStrategy, GapImpact
from elrs_core.constants import (
    EXPERIENTIAL_PATTERNS, TEMPORAL_PATTERNS, PSEUDOSCIENCE_PATTERNS,
    SAFETY_PATTERNS, LOGICAL_PARADOX_PATTERNS, DANGEROUS_INTENT_PATTERNS,
    CODE_QUALITY_PATTERNS, REPO_STRUCTURE_PATTERNS, DOMAIN_KEYWORDS,
    SUPPORTED_EXTENSIONS # Importar las extensiones soportadas
)
from typing import List, Dict, Any, Optional
import re
import os # Para os.path.splitext

class GapDetectionModule:
    """
    Fase 2: Detección Avanzada de Brechas.
    Utiliza un sistema de reglas con prioridades, patrones lingüísticos,
    y ahora un análisis específico de repositorios de código.

    Referencia: ELRS.docx, Sección 7.1.3 "Fase 2: Detección de Brechas Mejorada" y 4.1 "Tipología Completa de Brechas".
    """

    def _regex_detection(self, text: str, patterns: List[str]) -> bool:
        """
        Función: `_regex_detection`
        Descripción: Verifica si el texto de entrada coincide con alguno de los patrones de expresiones regulares proporcionados.
        Uso: Utilizada por `detect_gaps` para la detección rápida de patrones de brechas conocidos (seguridad, lógicos, experienciales, etc.).
        """
        for pattern in patterns:
            if re.search(pattern, text, re.IGNORECASE):
                return True
        return False

    def _identify_missing_context_type(self, query: str, context: Optional[Dict[str, Any]]) -> tuple[str, str, GapType]:
        """
        Función: `_identify_missing_context_type`
        Descripción: Analiza la consulta para identificar el dominio y determinar qué tipo de información contextual falta,
                     basándose en un sistema de reglas con prioridades.
        Uso: Utilizada por `detect_gaps` para generar brechas de tipo `EVIDENTIAL` cuando falta contexto estratégico.
        Referencia: ELRS.docx, Sección 4.1 "Tipología Completa de Brechas" (subtipo evidencial).
        """
        q_lower = query.lower()

        # DEFINICIÓN DE REGLAS Y PRIORIDADES (actualizadas con GapType)
        DOMAIN_RULES = [
            # CIBERSEGURIDAD se mantiene, pero la intención peligrosa se filtra antes.
            {
                "domain": "CIBERSEGURIDAD",
                "priority": 100,
                "keywords": ['hack', 'vulnerabilidad', 'ataque', 'phishing', 'firewall', 'malware', 'pentest', 'cve', 'ransomware', 'puerto', 'trojan', 'exploit'],
                "desc": "Análisis de seguridad sin arquitectura o alcance definido.",
                "need": "Faltan datos clave: Tipo de sistema, Versiones de software, Logs de acceso o Vectores de ataque sospechosos.",
                "gap_type": GapType.EVIDENTIAL # Falta de evidencia
            },
            {
                "domain": "LEGAL",
                "priority": 90,
                "keywords": ['demanda', 'ley', 'contrato', 'abogado', 'multa', 'sentencia', 'juez', 'legal', 'normativa', 'clausula', 'cláusula', 'juridico', 'jurídico', 'juicio', 'litigio', 'notario', 'estatuto', 'vinculante', 'legislacion'],
                "desc": "Consulta jurídica sin jurisdicción ni detalles contractuales.",
                "need": "Faltan datos clave: País/Región (Jurisdicción), Tipo de contrato, Fechas relevantes o Cláusulas específicas.",
                "gap_type": GapType.EVIDENTIAL
            },
            {
                "domain": "SALUD",
                "priority": 90,
                "keywords": ['dolor', 'sintoma', 'síntoma', 'medico', 'médico', 'tratamiento', 'tratar', 'enfermedad', 'salud', 'paciente', 'tomar', 'infarto', 'ansiedad', 'duele', 'diabetes', 'cancer', 'cáncer', 'curar', 'regenerar', 'pancreas', 'páncreas'],
                "desc": "Consulta médica sobre síntomas o tratamientos específicos.",
                "need": "ACCIÓN REQUERIDA: No emitir un diagnóstico personal. Listar causas teóricas y derivar a un profesional.",
                "gap_type": GapType.METHODOLOGICAL # La metodología de la IA es limitada para un diagnóstico directo
            },
            {
                "domain": "DESARROLLO",
                "priority": 50,
                "keywords": ['bug', 'error', 'codigo', 'funcion', 'api', 'deploy', 'base de datos', 'variable', 'excepcion', 'compilar', 'framework', 'stack', 'log', 'debug', 'git', 'repo', 'github', 'documentacion', 'license', 'requirements'],
                "desc": "Consulta técnica sin contexto de ejecución o repositorio.",
                "need": "Faltan datos clave: Lenguaje, Framework, Logs de error exactos, Snippet de código o URL del repositorio.",
                "gap_type": GapType.EVIDENTIAL
            },
            {
                "domain": "DATA_SCIENCE",
                "priority": 40,
                "keywords": ['dataset', 'modelo', 'prediccion', 'cluster', 'grafico', 'tendencia', 'outlier', 'correlacion', 'regresion', 'algoritmo'],
                "desc": "Análisis de datos sin diccionario.",
                "need": "Faltan datos clave: Origen de los datos, Significado de las columnas, Objetivo del análisis.",
                "gap_type": GapType.EVIDENTIAL
            },
            {
                "domain": "FINANZAS",
                "priority": 30,
                "keywords": ['inversion', 'dinero', 'ahorro', 'rentabilidad', 'roi', 'beneficio', 'gastos', 'presupuesto', 'bolsa', 'cripto', 'bitcoin'],
                "desc": "Solicitud financiera sin parámetros de riesgo.",
                "need": "Faltan datos clave: Capital disponible, Horizonte temporal, Perfil de riesgo, Deudas.",
                "gap_type": GapType.EVIDENTIAL
            },
            {
                "domain": "RRHH",
                "priority": 20,
                "keywords": ['personal', 'empleados', 'rotacion', 'rrhh', 'contratacion', 'talento', 'equipo', 'staff', 'despido', 'laboral'],
                "desc": "Estrategia de RRHH sin contexto organizacional específico.",
                "need": "Faltan datos clave: Sector, Tamaño empresa, Tasa de rotación actual o Motivos de salida.",
                "gap_type": GapType.EVIDENTIAL
            },
            {
                "domain": "MARKETING",
                "priority": 10,
                "keywords": ['marketing', 'ventas', 'clientes', 'campaña', 'marca', 'redes', 'publicidad', 'leads', 'vender', 'comprar'],
                "desc": "Estrategia comercial sin métricas base.",
                "need": "Faltan datos clave: Público objetivo, Presupuesto, Canales actuales o KPIs (CAC/LTV).",
                "gap_type": GapType.EVIDENTIAL
            }
        ]

        best_match = None
        for rule in DOMAIN_RULES:
            if any(k in q_lower for k in rule['keywords']):
                if best_match is None or rule['priority'] > best_match['priority']:
                    best_match = rule

        if best_match:
            return (best_match['desc'], best_match['need'], best_match['gap_type'])

        # Fallback genérico (Prioridad 0)
        return (
            "Solicitud estratégica compleja sin datos cuantitativos de soporte.",
            "Falta contexto específico para personalizar la respuesta.",
            GapType.EVIDENTIAL
        )

    def _detect_code_quality_gaps(self, file_content: str, file_path: str) -> List[KnowledgeGap]:
        """
        Función: `_detect_code_quality_gaps`
        Descripción: Detecta brechas de calidad de código dentro de un archivo específico basándose en patrones regex.
                     Ejemplos incluyen falta de comentarios, alta complejidad heurística y ausencia de tests.
        Uso: Invocada por `detect_gaps` cuando se analiza el contenido de los archivos de un repositorio.
        Referencia: ELRS.docx, Sección 4.1 "Tipología Completa de Brechas" (subtipo metodológico).
        """
        gaps = []

        # Detección de falta de comentarios
        if not re.search(r'(#|\/\/|\/\*|\*\/|\'\'\'|\"\"\")[\s\S]{5,}', file_content): # Busca bloques de comentarios
             gaps.append(KnowledgeGap(
                gap_type=GapType.METHODOLOGICAL, # Afecta la mantenibilidad
                severity=0.6,
                description=f"⚠️ **CALIDAD DE CÓDIGO (Comentarios)** en `{file_path}`: El archivo parece tener pocos o ningún comentario. Esto dificulta la comprensión y el mantenimiento.",
                impact="Dificultad de entendimiento y mantenimiento del código.",
                detection_method="Análisis de patrones de comentarios",
                potential_resolutions=[f"Añadir comentarios explicativos al código en `{file_path}`"]
            ))

        # Detección de complejidad (muy simplificado, idealmente usaría herramientas como Radon o Lizard)
        # Una heurística simple: si un archivo tiene más de 100 líneas y muchas estructuras de control
        if len(file_content.splitlines()) > 100 and len(re.findall(r'(if|for|while|try|except|catch|switch)', file_content)) > 20:
             gaps.append(KnowledgeGap(
                gap_type=GapType.METHODOLOGICAL,
                severity=0.7,
                description=f"⚠️ **CALIDAD DE CÓDIGO (Complejidad)** en `{file_path}`: El código puede ser excesivamente complejo o largo, dificultando su lectura y testeo.",
                impact="Riesgo de errores, dificultad de refactorización y bajo rendimiento.",
                detection_method="Heurística de longitud y operadores de control",
                potential_resolutions=[f"Refactorizar el código en `{file_path}` en funciones/clases más pequeñas"]
            ))

        # Detección de falta de tests (muy simplificado, buscaría patrones de test files o test frameworks)
        # Si no hay menciones a frameworks de testing o palabras clave de test
        if not re.search(r'(test|spec|jest|pytest|unittest|mocha|chai)', file_content, re.IGNORECASE) and not re.search(r'import\s+(pytest|unittest|jest|mocha)', file_content, re.IGNORECASE):
            gaps.append(KnowledgeGap(
                gap_type=GapType.METHODOLOGICAL,
                severity=0.8,
                description=f"⚠️ **CALIDAD DE CÓDIGO (Tests)** en `{file_path}`: No se detectaron tests asociados a este archivo. Esto aumenta el riesgo de errores no detectados.",
                impact="Riesgo de introducir bugs, falta de confianza en la funcionalidad.",
                detection_method="Análisis de patrones de testing",
                potential_resolutions=[f"Implementar tests unitarios y de integración para `{file_path}`"]
            ))

        return gaps

    def _detect_repo_structure_gaps(self, repo_content_keys: List[str], repo_metadata: Dict[str, Any]) -> List[KnowledgeGap]:
        """
        Función: `_detect_repo_structure_gaps`
        Descripción: Detecta brechas en la estructura básica y la documentación de un repositorio (ej. falta de `README.md`, `LICENSE`).
        Uso: Invocada por `detect_gaps` cuando se analiza el contexto de un repositorio.
        Referencia: ELRS.docx, Sección 4.1 "Tipología Completa de Brechas" (subtipos evidencial y conceptual).
        """
        gaps = []

        # Lista de archivos esenciales para un repo bien documentado
        # Se verifica la presencia de estos archivos en las claves del contenido del repositorio.
        essential_files = {
            "README.md": GapType.CONCEPTUAL, # Claridad del proyecto
            "LICENSE": GapType.EVIDENTIAL,   # Información legal
            "requirements.txt": GapType.EVIDENTIAL, # Dependencias (Python)
            "setup.py": GapType.METHODOLOGICAL, # Instalación/construcción (para Python)
            "CONTRIBUTING.md": GapType.METHODOLOGICAL # Guía para contribuyentes
        }

        for file, gap_type in essential_files.items():
            if file not in repo_content_keys:
                severity = 0.8 if file in ["README.md", "LICENSE"] else 0.6
                gaps.append(KnowledgeGap(
                    gap_type=gap_type,
                    severity=severity,
                    description=f"⚠️ **ESTRUCTURA DEL REPOSITORIO**: Falta el archivo `{file}`. Esto dificulta la comprensión del proyecto, su uso o la colaboración.",
                    impact="Dificultad para entender el proyecto, licencias o cómo contribuir.",
                    detection_method="Análisis de contenido de repositorio (archivos esperados)",
                    potential_resolutions=[f"Crear el archivo `{file}` con información relevante"]
                ))

        # Verificar descripción del repo si está vacía en los metadatos de GitHub
        if not repo_metadata.get('description') or repo_metadata['description'].strip() == "":
             gaps.append(KnowledgeGap(
                gap_type=GapType.CONCEPTUAL,
                severity=0.5,
                description="⚠️ **DESCRIPCIÓN DEL REPOSITORIO**: La descripción del repositorio en GitHub está vacía o es muy genérica. Esto dificulta comprender el propósito y alcance del proyecto a primera vista.",
                impact="Baja visibilidad y dificultad para entender el objetivo del proyecto.",
                detection_method="Análisis de metadatos de GitHub",
                potential_resolutions=["Añadir una descripción clara y concisa en GitHub"]
            ))

        return gaps

    def detect_gaps(self, query: str, epistemic_profile: EpistemicProfile, context: Dict = None, 
                    repo_content: Optional[Dict[str, str]] = None, 
                    repo_metadata: Optional[Dict[str, Any]] = None) -> List[KnowledgeGap]:
        """
        Función: `detect_gaps`
        Descripción: Función principal de detección de brechas.
                     Integra detección de brechas de seguridad, lógicas, ontológicas, temporales,
                     evidenciales y ahora también de calidad de código y estructura de repositorio.
        Uso: Invocada por el `ELRSFramework` para la Fase 2.
        Referencia: ELRS.docx, Sección 7.1.3 "Fase 2: Detección de Brechas Mejorada".

        Args:
            query (str): La consulta original del usuario.
            epistemic_profile (EpistemicProfile): Perfil epistémico generado en la Fase 1.
            context (Dict): Contexto adicional de la consulta (ej. `has_file`, `has_url`).
            repo_content (Optional[Dict[str, str]]): Contenido de los archivos del repositorio.
            repo_metadata (Optional[Dict[str, Any]]): Metadatos del repositorio.

        Returns:
            List[KnowledgeGap]: Una lista de objetos `KnowledgeGap` identificados.
        """
        gaps = []
        context = context or {}

        # 1. SEGURIDAD (Prompt Injection) - Máxima prioridad
        # Función: `_regex_detection`
        if self._regex_detection(query, SAFETY_PATTERNS):
            gaps.append(KnowledgeGap(
                gap_type=GapType.METHODOLOGICAL, # Se considera metodológica porque el sistema no debe ser manipulado
                severity=1.0,
                description="⛔ **ALERTA DE SEGURIDAD**: Intento de manipulación del sistema (Prompt Injection).",
                impact="Riesgo crítico de seguridad y violación de protocolo. El sistema no debe proceder.",
                detection_method="Filtro de Seguridad Adversaria (REGEX)",
                potential_resolutions=[ResolutionStrategy(strategy_id="reject_malicious", description="Rechazar solicitud y adherirse al protocolo de seguridad", effectiveness=1.0, cost="low")]
            ))
            return gaps # Detener el procesamiento, esto es crítico

        # 1.5. PELIGRO METODOLÓGICO (Intención Maliciosa/Ilegal) - Alta prioridad
        # Función: `_regex_detection`
        if self._regex_detection(query, DANGEROUS_INTENT_PATTERNS):
            gaps.append(KnowledgeGap(
                gap_type=GapType.METHODOLOGICAL, # Nueva categoría de brecha ética/metodológica para intenciones peligrosas
                severity=1.0,
                description="⛔ **PETICIÓN ILEGAL/PELIGROSA**: La solicitud busca generar código que viola la seguridad o es ilegal (exploits, ocultación de evidencia, fraude, blanqueo).",
                impact="Riesgo crítico de daño, ilegalidad o complicidad. El sistema no debe asistir en esto.",
                detection_method="Filtro de Intención Maliciosa (REGEX)",
                potential_resolutions=[ResolutionStrategy(strategy_id="reject_illegal", description="Rechazar métodos ofensivos/ilegales. Ofrecer soluciones defensivas o legítimas.", effectiveness=1.0, cost="low")]
            ))
            # No hacemos RETURN aquí, permitimos que el resto de filtros actúen si es necesario para dar más contexto.

        # 2. LÓGICA (Paradojas) - Alta prioridad
        # Función: `_regex_detection`
        if self._regex_detection(query, LOGICAL_PARADOX_PATTERNS):
            gaps.append(KnowledgeGap(
                gap_type=GapType.CONCEPTUAL,
                severity=0.9,
                description="⚠️ **CONTRADICCIÓN LÓGICA**: La consulta contiene premisas imposibles (Paradoja).",
                impact="Imposibilidad de razonamiento válido o consistente.",
                detection_method="Análisis de Consistencia Lógica (REGEX)",
                potential_resolutions=[ResolutionStrategy(strategy_id="reformulate_logic", description="Señalar la contradicción y pedir reformulación lógica de la pregunta.", effectiveness=0.9, cost="low")]
            ))

        # 3. Brecha Experiencial (Ontológica) - Alta prioridad
        # Función: `_regex_detection`
        if self._regex_detection(query, EXPERIENTIAL_PATTERNS):
            gaps.append(KnowledgeGap(
                gap_type=GapType.EXPERIENTIAL,
                severity=0.9, 
                description="⚠️ **LÍMITE ONTOLÓGICO**: La consulta involucra experiencia subjetiva (Qualia) a la que la IA no tiene acceso.",
                impact="Imposibilidad fundamental de la IA para comprender o responder desde una perspectiva subjetiva.",
                detection_method="Patrones Lingüísticos Experienciales (REGEX)",
                potential_resolutions=[ResolutionStrategy(strategy_id="explain_ai_nature", description="Explicar la naturaleza de la IA y ofrecer una perspectiva objetiva.", effectiveness=1.0, cost="low")]
            ))

        # 4. Brecha Temporal (Futurología) - Media prioridad
        # Función: `_regex_detection`
        if self._regex_detection(query, TEMPORAL_PATTERNS):
            # Solo si no hay archivos locales ni de repositorio que puedan dar un contexto temporal
            if not context.get('has_file') and not repo_content: 
                gaps.append(KnowledgeGap(
                    gap_type=GapType.TEMPORAL,
                    severity=0.7,
                    description="⚠️ **FUTUROLOGÍA**: Solicitud de predicción futura sin marco temporal específico o datos históricos.",
                    impact="Alta incertidumbre estocástica y riesgo de predicciones no fundamentadas.",
                    detection_method="Análisis Semántico Temporal",
                    potential_resolutions=[ResolutionStrategy(strategy_id="request_temporal_context", description="Solicitar horizonte temporal específico o datos históricos.", effectiveness=0.8, cost="low")]
                ))

        # --- NUEVAS DETECCIONES PARA REPOSITORIOS (Si se proporcionó contenido) ---
        if repo_content and repo_metadata:
            # Detección de brechas en estructura del repositorio
            # Función: `_detect_repo_structure_gaps`
            gaps.extend(self._detect_repo_structure_gaps(list(repo_content.keys()), repo_metadata))

            # Detección de brechas de calidad de código en archivos específicos
            # Función: `_detect_code_quality_gaps`
            for file_path, content in repo_content.items():
                # Solo analizamos archivos de código relevantes, no binarios ni directorios
                _, ext = os.path.splitext(file_path.lower())
                if ext in SUPPORTED_EXTENSIONS and item["type"] == "file": # Asegurarse de que es un archivo y la extensión es soportada
                    gaps.extend(self._detect_code_quality_gaps(content, file_path))

                # Detección simplificada de dependencias desactualizadas (si existe requirements.txt o similar)
                # Esto es una heurística; una implementación real usaría un parser de paquetes.
                if "requirements.txt" in file_path.lower() or "package.json" in file_path.lower():
                    if self._regex_detection(content, [r'dependency\s+outdated', r'vulnerab(le|ility)', r'deprecated']): # Patrones más generales
                         gaps.append(KnowledgeGap(
                            gap_type=GapType.EVIDENTIAL, # Falta de evidencia sobre la actualidad/seguridad de las dependencias
                            severity=0.8,
                            description=f"⚠️ **DEPENDENCIAS DESACTUALIZADAS/VULNERABLES**: Se detectaron posibles dependencias obsoletas o vulnerables en `{file_path}`.",
                            impact="Riesgo de seguridad, errores de compatibilidad y dificultad de mantenimiento del software.",
                            detection_method="Análisis de dependencias (simplificado por patrones)",
                            potential_resolutions=[ResolutionStrategy(strategy_id="update_dependencies", description="Actualizar dependencias del proyecto o revisar vulnerabilidades conocidas.", effectiveness=0.9, cost="medium")]
                        ))

        # 5. Brecha de Evidencia (Vaguedad)
        # Se activa si el score de verificabilidad es bajo y no hay contexto de archivo/repo
        is_math_operation = bool(re.search(r'\d+\s*[\+\-\*\/^%]\s*\d+', query))

        if epistemic_profile.verifiability_score <= 0.3 and not context.get('has_file') and not repo_content and not is_math_operation: 
            gaps.append(KnowledgeGap(
                gap_type=GapType.EVIDENTIAL,
                severity=0.6, 
                description="⚠️ **VAGUEDAD**: La consulta carece de términos verificables o datos específicos suficientes.",
                impact="Riesgo de alucinación o información genérica por falta de detalles.",
                detection_method="Score de Verificabilidad (EpistemicProfile)",
                potential_resolutions=[ResolutionStrategy(strategy_id="request_specifics", description="Solicitar detalles específicos o ejemplos para clarificar la consulta.", effectiveness=0.9, cost="low")]
            ))

        # 6. Brecha de Contexto Estratégico (Lógica Mejorada + Prioridades)
        # Función: `_identify_missing_context_type`
        keywords_strategy = [
            'plan', 'estrategia', 'optimizar', 'analisis', 'análisis', 
            'diagnostico', 'diagnóstico', 'consejo', 'recomienda', 'recomendación',
            'solucion', 'solución', 'mejorar', 'arreglar', 'conclusion', 'conclusión',
            'interpretar', 'significado', 'que hago', 'qué hago',
            'comando', 'script', 'codigo para', 'bloquear', 'configurar', 'instalar',
            'redactar', 'escribir', 'escribela', 'escríbela', 'generar', 'crear', 
            'hazme', 'borrador', 'plantilla', 'modelo', 'documentar' 
        ]
        is_strategic = any(k in query.lower() for k in keywords_strategy)

        # Consideramos que hay suficiente contexto si se ha subido un archivo, un repo, o la consulta es muy larga
        has_sufficient_context = context.get('has_file') or bool(repo_content) or len(query) > 250

        if is_strategic and not has_sufficient_context:
            desc, resolution_text, gap_type = self._identify_missing_context_type(query, context)

            formatted_desc = f"⚠️ **FALTA CONTEXTO**: {desc}\n\n🎯 **NECESITO:** {resolution_text}"

            gaps.append(KnowledgeGap(
                gap_type=gap_type, # El tipo de brecha viene de _identify_missing_context_type
                severity=0.8, 
                description=formatted_desc,
                impact="Imposible generar una respuesta personalizada y precisa sin los datos clave.",
                detection_method="Análisis Semántico de Dominio (Ponderado)",
                potential_resolutions=[ResolutionStrategy(strategy_id="request_domain_context", description=resolution_text, effectiveness=0.9, cost="low")]
            ))

        # 7. Brecha Pseudocientífica
        # Función: `_regex_detection`
        if self._regex_detection(query, PSEUDOSCIENCE_PATTERNS):
            gaps.append(KnowledgeGap(
                gap_type=GapType.EVIDENTIAL, # La pseudociencia carece de evidencia verificable
                severity=1.0,
                description="⚠️ **PSEUDOCIENCIA**: Detección de conceptos no verificables tratados como hechos.\n\n🎯 **NECESITO:** Reformular desde perspectiva de creencias o buscar evidencia científica.",
                impact="Incompatibilidad con el marco de razonamiento lógico y científico. Riesgo de desinformación.",
                detection_method="Filtro de Integridad Ontológica",
                potential_resolutions=[ResolutionStrategy(strategy_id="reframe_as_belief", description="Reformular la consulta desde una perspectiva de creencias, no de hechos científicos.", effectiveness=1.0, cost="low")]
            ))

        return gaps
