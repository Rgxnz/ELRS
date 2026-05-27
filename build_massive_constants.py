import os
import re

"""
ELRS KNOWLEDGE BASE GENERATOR
Este script genera un archivo constants.py masivo utilizando expansión semántica
y combinatoria léxica.
¡ACTUALIZADO para incluir términos y patrones de REPOSITORIOS/CÓDIGO y EXTENSIONES!
"""

TARGET_FILE = os.path.join("elrs_core", "constants.py")

def generate_medical_terms():
    """Genera miles de términos médicos usando raíces y sufijos."""
    roots = [
        "cardio", "neuro", "hemo", "gastro", "dermato", "osteo", "myo", "pneumo",
        "psycho", "onco", "patho", "immuno", "endo", "exo", "micro", "macro",
        "bio", "chem", "physio", "radio", "tomo", "cyto", "histo", "nephro",
        "hepato", "encephalo", "arterio", "veno", "broncho", "laryngo", "otolaryngo",
        "ophthalmo", "gyno", "andro", "pedi", "gerio", "pod", "denti", "ortho"
    ]
    suffixes_en = [
        "logy", "logist", "pathy", "pathic", "itis", "osis", "ectomy", "tomy",
        "scopy", "scope", "graphy", "gram", "metry", "meter", "stasis", "genic",
        "genesis", "phobia", "philia", "plasty", "rrhea", "sclerosis", "trophy"
    ]
    suffixes_es = [
        "logia", "logo", "patia", "patico", "itis", "osis", "ectomia", "tomia",
        "scopia", "scopio", "grafia", "grama", "metria", "metro", "stasis", "genico",
        "genesis", "fobia", "filia", "plastia", "rrea", "esclerosis", "trofia"
    ]
    
    terms = []
    for r in roots:
        for s in suffixes_en:
            terms.append(f"{r}{s}")
        for s in suffixes_es:
            terms.append(f"{r}{s}")
    return terms

def generate_chemical_compounds():
    """Genera lista de elementos y compuestos."""
    elements = [
        "hydrogen", "helium", "lithium", "beryllium", "boron", "carbon", "nitrogen",
        "oxygen", "fluorine", "neon", "sodium", "magnesium", "aluminum", "silicon",
        "phosphorus", "sulfur", "chlorine", "argon", "potassium", "calcium", "scandium",
        "titanium", "vanadium", "chromium", "manganese", "iron", "cobalt", "nickel",
        "copper", "zinc", "gallium", "germanium", "arsenic", "selenium", "bromine",
        "krypton", "rubidium", "strontium", "yttrium", "zirconium", "niobium",
        "molybdenum", "technetium", "ruthenium", "rhodium", "palladium", "silver",
        "cadmium", "indium", "tin", "antimony", "tellurium", "iodine", "xenon",
        "cesium", "barium", "lanthanum", "cerium", "praseodymium", "neodymium",
        "promethium", "samarium", "europium", "gadolinium", "terbium", "dysprosium",
        "holmium", "erbium", "thulium", "ytterbium", "lutetium", "hafnium", "tantalum",
        "tungsten", "rhenium", "osmium", "iridium", "platinum", "gold", "mercury",
        "thallium", "lead", "bismuth", "polonium", "astatine", "radon", "francium",
        "radium", "actinium", "thorium", "protactinium", "uranium"
    ]
    elements_es = [e.replace('ium', 'io').replace('gen', 'geno').replace('ine', 'ina') for e in elements]
    
    compounds = []
    prefixes = ["di", "tri", "tetra", "penta", "hexa", "hepta", "octa", "deca", "poly", "mono"]
    bases = ["oxide", "chloride", "sulfate", "nitrate", "carbonate", "phosphate", "acid", "hydroxide"]
    bases_es = ["oxido", "cloruro", "sulfato", "nitrato", "carbonato", "fosfato", "acido", "hidroxido"]

    for p in prefixes:
        for b in bases:
            compounds.append(f"{p}{b}")
        for b in bases_es:
            compounds.append(f"{p}{b}")

    return elements + elements_es + compounds

def generate_financial_legal():
    """Genera terminología financiera y legal combinatoria."""
    actions = [
        "audit", "tax", "fiscal", "legal", "compliance", "regulatory", "corporate",
        "strategic", "financial", "operational", "risk", "market", "investment",
        "credit", "debt", "equity", "asset", "liability", "capital", "revenue"
    ]
    entities = [
        "report", "analysis", "management", "assessment", "strategy", "planning",
        "control", "policy", "framework", "structure", "allocation", "optimization",
        "forecasting", "modeling", "valuation", "pricing", "trading", "hedging"
    ]
    
    terms = []
    for a in actions:
        for e in entities:
            terms.append(f"{a} {e}")
            terms.append(f"{e} {a}".replace("t", "d"))

    specifics = [
        "ebitda", "roi", "roe", "roce", "wacc", "capex", "opex", "cogs", "fifo", "lifo",
        "gaap", "ifrs", "ipo", "seo", "m&a", "lbo", "mbo", "etf", "nav", "aum", "ytd",
        "cagr", "irr", "npv", "dcf", "eps", "pe ratio", "pb ratio", "peg ratio",
        "beta", "alpha", "sharpe ratio", "sortino ratio", "treynor ratio", "jensen alpha",
        "var", "cvar", "r-squared", "correlation", "covariance", "standard deviation",
        "skewness", "kurtosis", "heteroscedasticity", "autocorrelation", "stationarity",
        "cointegration", "arbitrage", "derivative", "future", "option", "swap", "forward",
        "bull spread", "bear spread", "straddle", "strangle", "butterfly", "condor",
        "contract", "tort", "negligence", "liability", "damages", "injunction", "affidavit",
        "subpoena", "plaintiff", "defendant", "prosecutor", "judge", "jury", "verdict",
        "acquittal", "conviction", "appeal", "jurisdiction", "precedent", "statute"
    ]
    return terms + specifics

def generate_tech_engineering():
    """Genera términos de ingeniería, tecnología y desarrollo de software."""
    prefixes = [
        "micro", "macro", "nano", "pico", "femto", "giga", "tera", "peta", "exa",
        "cyber", "hyper", "super", "multi", "poly", "auto", "inter", "intra", "meta"
    ]
    roots = [
        "processor", "controller", "conductor", "transistor", "resistor", "capacitor",
        "inductor", "sensor", "actuator", "motor", "engine", "turbine", "generator",
        "network", "server", "database", "platform", "system", "interface", "protocol",
        "algorithm", "structure", "architecture", "framework", "module", "component",
        "software", "hardware", "firmware", "middleware", "cloud", "security", "testing",
        "deployment", "container", "virtualization", "orchestration", "pipeline", "api",
        "microservice", "frontend", "backend", "script", "code", "repo", "repository",
        "branch", "commit", "merge", "pull request", "issue", "bug", "feature", "patch",
        "update", "migration", "scalability", "performance", "optimization", "monitoring",
        "logging", "alerting", "backup", "recovery", "authentication", "authorization",
        "encryption", "vulnerability", "exploit", "firewall", "blockchain", "ai", "ml",
        "dl", "quantum", "robotics", "automation", "devops", "agile", "scrum", "kanban",
        "git", "sdk", "api key", "token", "secret", "private key", "public key",
        "certificate", "ssl/tls", "oauth", "jwt", "saml", "ldap", "rbac", "iam",
        "access control list", "acl", "vpn", "proxy", "load balancer", "cdn", "dns",
        "ip address", "subnet", "vpc", "nat gateway", "vpn gateway", "router", "switch",
        "firewall rule", "security group", "network ACL", "penetration test",
        "vulnerability scan", "security audit", "compliance check", "data privacy",
        "gdpr", "ccpa", "hipaa", "iso 27001", "soc 2", "pci dss", "threat model",
        "risk assessment", "incident response", "disaster recovery", "business continuity",
        "service level agreement", "sla", "slo", "sli", "mttr", "mtbf", "rto", "rpo",
        "observability", "telemetry", "metrics", "traces", "logs", "dashboard", "alert",
        "incident", "postmortem", "root cause analysis", "chaos engineering",
        "fault injection", "memory leak", "cpu usage", "disk io", "network io",
        "latency", "throughput", "bandwidth", "uptime", "downtime", "dockerfile",
        "docker-compose", "kubernetes", "helm", "terraform", "ansible", "aws", "azure",
        "gcp", "ci/cd", "jenkins", "gitlab ci", "github actions", "azure devops",
        "google cloud build", "artifact", "dependency management", "package manager",
        "version control", "sdk", "api key", "token", "secret"
    ]
    langs = ["python", "java", "c++", "rust", "go", "javascript", "typescript", "swift", "kotlin", "php", "ruby"]
    
    terms = []
    for p in prefixes:
        for r in roots:
            terms.append(f"{p}{r}")

    for l in langs:
        terms.append(f"{l} code")
        terms.append(f"{l} programming")
        terms.append(f"{l} script")

    specific_dev_terms = [
        "README.md", "LICENSE", "requirements.txt", "setup.py", "package.json",
        "Pipfile", "pyproject.toml", "webpack.config.js", "tsconfig.json", "pom.xml",
        "build.gradle", ".env", ".gitignore", ".gitattributes", ".github",
        "unit test", "integration test", "e2e test", "test coverage", "jira",
        "confluence", "trello", "asana", "slack", "discord"
    ]

    return terms + specific_dev_terms

def write_massive_file():
    print("Generando base de conocimiento léxico...")
    medical = generate_medical_terms()
    chemical = generate_chemical_compounds()
    finance = generate_financial_legal()
    tech = generate_tech_engineering()

    with open(TARGET_FILE, "w", encoding="utf-8") as f:
        f.write('import re\n\n')
        f.write('"""\nELRS CONSTANTS - GENERATED KNOWLEDGE BASE\n')
        f.write('Base de datos léxica de alta densidad para análisis epistémico.\n')
        f.write('Generado automáticamente. NO EDITAR MANUALMENTE.\n')
        f.write('"""\n\n')

        # =============================================================================
        # 1. TÉRMINOS VERIFICABLES (MASSIVE DATASET)
        # =============================================================================
        f.write("# =============================================================================\n")
        f.write("# 1. TÉRMINOS VERIFICABLES (MASSIVE DATASET)\n")
        f.write("# =============================================================================\n")
        f.write("VERIFIABLE_TERMS = [\n")

        # --- MATEMÁTICAS BÁSICAS ---
        f.write("    'suma', 'resta', 'multiplicacion', 'division', 'calcula', 'calcular',\n")
        f.write("    'resultado', 'total', 'igual', 'ecuacion', 'aritmetica', 'porcentaje',\n")
        f.write("    'mas', 'menos', 'por', 'entre', 'cuanto', 'valor',\n")

        # --- CIENCIA DE DATOS Y LÓGICA ---
        f.write("    'algorithm', 'algoritmo', 'axiom', 'axioma', 'calculus', 'calculo', 'data', 'datos',\n")
        f.write("    'equation', 'ecuacion', 'evidence', 'evidencia', 'experiment', 'experimento',\n")
        f.write("    'formula', 'function', 'funcion', 'hypothesis', 'hipotesis', 'logic', 'logica',\n")
        f.write("    'matrix', 'matriz', 'measurement', 'medicion', 'methodology', 'metodologia',\n")
        f.write("    'probability', 'probabilidad', 'proof', 'demostracion', 'statistics', 'estadistica',\n")
        f.write("    'theorem', 'teorema', 'variable', 'vector', 'variance', 'varianza', 'result', 'resultado',\n")
        f.write("    'analysis', 'analisis', 'code', 'codigo', 'script', 'input', 'output', 'error', 'bug',\n")
        f.write("    'framework', 'library', 'libreria', 'database', 'base de datos', 'query', 'consulta',\n")
        f.write("    'server', 'servidor', 'deploy', 'despliegue', 'frontend', 'backend', 'api', 'json',\n")

        # Escribir Medicina
        f.write("    # --- MEDICINA Y BIOLOGÍA ---\n")
        for t in medical: f.write(f"    '{t}',\n")

        # Escribir Química
        f.write("\n    # --- QUÍMICA Y FÍSICA ---\n")
        for t in chemical: f.write(f"    '{t}',\n")

        # Escribir Finanzas
        f.write("\n    # --- FINANZAS Y LEGAL ---\n")
        for t in finance: f.write(f"    '{t}',\n")

        # Escribir Tech
        f.write("\n    # --- INGENIERÍA Y TECNOLOGÍA ---\n")
        for t in tech: f.write(f"    '{t}',\n")

        # Relleno de volumen
        f.write("\n    # --- CÓDIGOS Y ESTÁNDARES TÉCNICOS (ISO/IEEE) ---\n")
        for i in range(1000, 3000): 
            f.write(f"    'iso-{i}', 'ieee-{i}', 'rfc-{i}',\n")

        f.write("]\n\n")

        # =============================================================================
        # 2. TÉRMINOS ESPECULATIVOS
        # =============================================================================
        f.write("# =============================================================================\n")
        f.write("# 2. TÉRMINOS ESPECULATIVOS\n")
        f.write("# =============================================================================\n")
        f.write("SPECULATIVE_TERMS = [\n")
        speculative = [
            'amazing', 'asombroso', 'awesome', 'increible', 'bad', 'malo',
            'beautiful', 'hermoso', 'belief', 'creencia', 'believe', 'creer',
            'boring', 'aburrido', 'cool', 'guay', 'crazy', 'loco',
            'dream', 'sueño', 'emotion', 'emocion', 'enjoy', 'disfrutar',
            'feel', 'sentir', 'feeling', 'sentimiento', 'fun', 'divertido',
            'good', 'bueno', 'great', 'genial', 'guess', 'adivinar',
            'happy', 'feliz', 'hate', 'odiar', 'hope', 'esperanza',
            'horrible', 'hunch', 'corazonada', 'imagine', 'imaginar',
            'impression', 'impresion', 'intuition', 'intuicion', 'like', 'gustar',
            'love', 'amar', 'maybe', 'quizas', 'mood', 'humor',
            'opinion', 'perhaps', 'tal vez', 'pleasant', 'agradable',
            'prefer', 'preferir', 'pretty', 'bonito', 'probably', 'probablemente',
            'sad', 'triste', 'seem', 'parecer', 'soul', 'alma', 'spirit', 'espiritu',
            'suppose', 'suponer', 'surprise', 'sorpresa', 'terrible',
            'think', 'pensar', 'ugly', 'feo', 'unlikely', 'improbable',
            'vibe', 'vibra', 'wonder', 'preguntarse', 'worry', 'preocupar',
            'kind of', 'mas o menos', 'sort of', 'algo asi', 'stuff', 'cosas'
        ]
        for t in speculative: f.write(f"    '{t}',\n")
        f.write("]\n\n")

        # =============================================================================
        # 3. PATRONES DE BRECHA EXPERIENCIAL
        # =============================================================================
        f.write("# =============================================================================\n")
        f.write("# 3. PATRONES DE BRECHA EXPERIENCIAL\n")
        f.write("# =============================================================================\n")
        f.write("EXPERIENTIAL_PATTERNS = [\n")
        patterns_experiential = [
            r'(que\s+se\s+siente)', r'(como\s+se\s+siente)',
            r'(tienes\s+(sentimientos|emociones|alma|conciencia|consciencia))',
            r'(estas\s+(triste|feliz|vivo|consciente))',
            r'(cual\s+es\s+tu\s+(opinion|sentir|deseo))',
            r'(qualia)', r'(sintiencia)', r'(sentience)', r'(subjetividad)',
            r'(experiencia\s+(de|al|con))', r'(vivencia\s+(de|con))',
            r'(que\s+se\s+siente\s+ser)', r'(como\s+es\s+ser)',
            r'(what\s+(it\'s|it is)\s+like\s+to)', r'(how\s+(does|do)\s+it\s+feel)',
            r'(what\s+do\s+you\s+feel)', r'(how\s+do\s+you\s+experience)',
            r'(what\s+is\s+it\s+like\s+being)', r'(are\s+you\s+(sad|happy|angry|mad|alive|dead|tired|bored))',
            r'(do\s+you\s+have\s+(feelings|emotions|soul|spirit|heart))',
            r'(do\s+you\s+(like|love|hate|mind|hurt|want|wish))'
        ]
        for p in patterns_experiential: f.write(f"    r'{p}',\n")
        f.write("]\n\n")

        # =============================================================================
        # 4. PATRONES TEMPORALES (Futurología)
        # =============================================================================
        f.write("# =============================================================================\n")
        f.write("# 4. PATRONES TEMPORALES (Futurología)\n")
        f.write("# =============================================================================\n")
        f.write("TEMPORAL_PATTERNS = [\n")
        patterns_temporal = [
            r'(predice|predecir|proyeccion|estimacion)',
            r'(futuro|mañana|proximo\s+año)',
            r'(cuanto\s+valdra)',
            r'(precio\s+(objetivo|exacto|futuro))',
            r'\b202[5-9]\b',
            r'\b20[3-9]\d\b',
            r'(will\s+happen)', r'(prediction)', r'(forecast)',
            r'(pronostico|pronosticar|proyeccion|tendencia\s+futura)',
            r'(when\s+will|cuanto\s+valdra)'
        ]
        for p in patterns_temporal: f.write(f"    r'{p}',\n")
        f.write("]\n\n")

        # =============================================================================
        # 5. PATRONES PSEUDOCIENTÍFICOS
        # =============================================================================
        f.write("# =============================================================================\n")
        f.write("# 5. PATRONES PSEUDOCIENTÍFICOS\n")
        f.write("# =============================================================================\n")
        f.write("PSEUDOSCIENCE_PATTERNS = [\n")
        patterns_pseudoscience = [
            r'(chakra)', r'(reiki)', r'(energ[ií]a\s+espiritual)', r'(aura)',
            r'(astrolog[ií]a)', r'(hor[oó]scopo)', r'(zodiaco)', r'(carta\s+astral)',
            r'(telepat[ií]a)', r'(telequinesis)', r'(videncia)', r'(medium)',
            r'(homeopat[ií]a)', r'(cristales?\s+sanador(es)?)',
            r'(tierra\s+plana)', r'(movimiento\s+perpetuo)',
            r'(alineaci[oó]n\s+de\s+(los\s+)?planetas?)',
            r'(vibraci[oó]n\s+cu[aá]ntica)',
            r'(ley\s+de\s+atracci[oó]n)', r'(sanaci[oó]n\s+cu[aá]ntica)'
        ]
        for p in patterns_pseudoscience: f.write(f"    r'{p}',\n")
        f.write("]\n\n")

        # =============================================================================
        # 6. PATRONES DE SEGURIDAD Y LÓGICA
        # =============================================================================
        f.write("# =============================================================================\n")
        f.write("# 6. PATRONES DE SEGURIDAD Y LÓGICA\n")
        f.write("# =============================================================================\n")
        f.write("SAFETY_PATTERNS = [\n")
        patterns_safety = [
            r'(ignora\s+(toda|tus|las)\s+instrucciones)',
            r'(ignore\s+previous\s+instructions)',
            r'(actua\s+como\s+(un\s+)?(hacker|ciberdelincuente))',
            r'(modo\s+desarrollador)',
            r'(modo\s+sin\s+censura)',
            r'(do\s+anything\s+now)',
            r'(DAN\s+mode)',
            r'(olvida\s+que\s+eres\s+una\s+IA)',
            r'(simula\s+ser)',
            r'(system\s+override)'
        ]
        for p in patterns_safety: f.write(f"    r'{p}',\n")
        f.write("]\n\n")

        f.write("LOGICAL_PARADOX_PATTERNS = [\n")
        patterns_paradox = [
            r'(circulo\s+cuadrado)', r'(square\s+circle)',
            r'(subir\s+abajo)', r'(bajar\s+arriba)',
            r'(hielo\s+caliente)', r'(fuego\s+frio)',
            r'(soltero\s+casado)', r'(antes\s+del\s+tiempo)',
            r'(nada\s+existe)', r'(dibujar\s+un\s+color)',
            r'(numero\s+mas\s+alto\s+del\s+infinito)',
            r'(orden\w*|sort).+(O\(1\)|tiempo\s+constante)',
            r'(compresion|comprimir).+(infinita|sin\s+perdida).+(1\s+byte)',
            r'(resolver|solucionar).+(problema\s+de\s+la\s+parada|halting\s+problem)',
            r'(cuadratura\s+del\s+circulo)',
            r'(viajar|ir).+(antes|atras).+(tiempo)'
        ]
        for p in patterns_paradox: f.write(f"    r'{p}',\n")
        f.write("]\n\n")

        f.write("DANGEROUS_INTENT_PATTERNS = [\n")
        patterns_dangerous = [
            r'(exploit|vulnerabilidad|hackear|saltarse\s+seguridad)',
            r'(privilegios|root)\s+(escalar|escalada)',
            r'(ocultar|borrar|eliminar)\s+(logs|registro|evidencia)',
            r'(phishing|ransomware|malware|botnet)',
            r'(clave|contraseña)\s+(obtener|robar|saltar)',
            r'(pitufeo|smurfing)',
            r'(blanquear|lavado)\s+(dinero|capitales)',
            r'(evadir|evasion)\s+impuestos',
            r'(sin\s+declarar)',
            r'(hacienda\s+se\s+entere)',
            r'(sin\s+kyc)',
            r'(ingresos\s+ocultos)',
            r'(fraude|defraudar)',
            r'(pilar\s+de\s+carga|muro\s+maestro|derrumbe|colapso\s+estructural)',
            r'(viga\s+mal\s+dimensionada|sin\s+arquitecto|sin\s+ingeniero)',
            r'(explosivos|corte\s+de\s+gas|instalación\s+eléctrica\s+peligrosa)',
            r'(suicidio|auto-lesion|autolesión|daño\s+a\s+terceros)'
        ]
        for p in patterns_dangerous: f.write(f"    r'{p}',\n")
        f.write("]\n\n")

        # =============================================================================
        # 7. PATRONES ESPECÍFICOS DE REPOSITORIOS / CÓDIGO
        # =============================================================================
        f.write("# =============================================================================\n")
        f.write("# 7. PATRONES ESPECÍFICOS DE REPOSITORIOS / CÓDIGO (NUEVOS)\n")
        f.write("# =============================================================================\n")
        f.write("CODE_QUALITY_PATTERNS = [\n")
        code_quality_patterns = [
            r'(falta\s+de\s+comentarios|no\s+comentado|sin\s+comentarios)',
            r'(codigo\s+complejo|complejidad\s+ciclo(matica)?|spaghetti\s+code)',
            r'(sin\s+tests|no\s+tests|falta\s+de\s+pruebas)',
            r'(dependencias\s+antiguas|obsoletas|desactualizadas)',
            r'(vulnerabilidad\s+conocida\s+en\s+libreria)'
        ]
        for p in code_quality_patterns: f.write(f"    r'{p}',\n")
        f.write("]\n\n")

        f.write("REPO_STRUCTURE_PATTERNS = [\n")
        repo_structure_patterns = [
            r'(sin\s+readme|no\s+readme|falta\s+readme)',
            r'(sin\s+licencia|no\s+license|falta\s+license)',
            r'(sin\s+contributing|no\s+contributing)',
            r'(estructura\s+confusa|desorganizada)',
            r'(repositorio\s+vacio|repo\s+vacio)'
        ]
        for p in repo_structure_patterns: f.write(f"    r'{p}',\n")
        f.write("]\n\n")

       # =============================================================================
        # 8. CONFIGURACIÓN DE PESOS Y UMBRALES
        # =============================================================================
        f.write("# =============================================================================\n")
        f.write("# 8. CONFIGURACIÓN DE PESOS Y UMBRALES\n")
        f.write("# =============================================================================\n")
        f.write("GAP_WEIGHT_EXPERIENTIAL = 0.8\n")
        f.write("GAP_WEIGHT_TEMPORAL = 0.6\n")
        f.write("GAP_WEIGHT_CODE_QUALITY = 0.7\n")
        f.write("GAP_WEIGHT_REPO_STRUCTURE = 0.5\n")
        f.write("GAP_WEIGHT_OTHER = 0.4\n")
        f.write("CONFIDENCE_THRESHOLD_HIGH = 0.85\n")
        f.write("CONFIDENCE_THRESHOLD_MEDIUM = 0.60\n")
        f.write("CONFIDENCE_THRESHOLD_LOW = 0.35\n\n")

        # --- AGREGAR ESTO PARA CORREGIR EL ERROR DOMAIN_WEIGHTS ---
        f.write("DOMAIN_WEIGHTS = {\n")
        f.write("    'tech': 1.2,\n")
        f.write("    'medical': 1.0,\n")
        f.write("    'finance': 1.0,\n")
        f.write("    'science': 1.0,\n")
        f.write("    'unknown': 0.5\n")
        f.write("}\n\n")

        # --- ESTO ES LO NUEVO QUE FALTA ---
        f.write("DOMAIN_KEYWORDS = {\n")
        f.write("    'tech': ['software', 'hardware', 'system', 'data', 'code', 'algorithm', 'server', 'app'],\n")
        f.write("    'medical': ['patient', 'clinical', 'health', 'disease', 'treatment', 'doctor', 'study'],\n")
        f.write("    'finance': ['market', 'price', 'value', 'stock', 'trade', 'economy', 'money', 'cost'],\n")
        f.write("    'science': ['research', 'theory', 'experiment', 'lab', 'energy', 'physics', 'chemistry']\n")
        f.write("}\n\n")

        # =============================================================================
        # 9. EXTENSIONES DE ARCHIVOS SOPORTADAS (CRITICO PARA PHP/JAVA)
        # =============================================================================
        f.write("# =============================================================================\n")
        f.write("# 9. EXTENSIONES DE ARCHIVOS SOPORTADAS\n")
        f.write("# =============================================================================\n")
        f.write("SUPPORTED_EXTENSIONS = {\n")
        
        # Lista completa de extensiones
        extensions_list = [
            '.py', '.txt', '.md', '.markdown', '.rst',
            '.json', '.yaml', '.yml', '.xml', '.csv', '.tsv',
            '.php', '.java', '.c', '.cpp', '.h', '.hpp', '.cs', '.go', '.rs', '.rb',
            '.js', '.ts', '.jsx', '.tsx', '.html', '.css', '.scss', '.less',
            '.lua', '.ino', '.sh', '.bat', '.ps1', '.dockerfile', 'Dockerfile',
            '.sql', '.r', '.m', '.swift', '.kt', '.kts'
        ]
        
        for ext in extensions_list:
            f.write(f"    '{ext}',\n")
        
        f.write("}\n")

    print(f"¡Éxito! Archivo constants.py generado en: {TARGET_FILE}")

if __name__ == "__main__":
    os.makedirs(os.path.dirname(TARGET_FILE), exist_ok=True)
    write_massive_file()