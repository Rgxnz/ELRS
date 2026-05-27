# elrs_core/github_client.py
import os
import requests
from typing import List, Dict, Any, Optional, Tuple
import base64
import re
from dotenv import load_dotenv

load_dotenv()  # Cargar variables de entorno desde el archivo .env

class GitHubClient:
    """
    Cliente para interactuar con la API de GitHub para obtener información
    de repositorios. Soporta autenticación con un Personal Access Token (PAT).

    Referencia: ELRS.docx, Sección 7.1.1 "Arquitectura del Algoritmo Principal" (como un componente de `ELRSKnowledgeBase`).
    """

    def __init__(self, token: Optional[str] = None):
        """
        Función: `__init__`
        Descripción: Inicializa el cliente de GitHub con el token de autenticación.
        Uso: Configuración inicial para el acceso a la API de GitHub.
        Args:
            token (Optional[str]): Token de acceso personal de GitHub. 
                                   Si es None, intentará leer GITHUB_TOKEN de las variables de entorno.
        """
        self.token = token or os.environ.get("GITHUB_TOKEN")
        self.base_url = "https://api.github.com"
        self.headers = {
            "Accept": "application/vnd.github.v3+json",
            "User-Agent": "ELRS-GitHub-Client"
        }
        if self.token:
            self.headers["Authorization"] = f"token {self.token}"
        else:
            print("ADVERTENCIA: GITHUB_TOKEN no encontrado. Las solicitudes a la API de GitHub pueden tener límites de tasa más estrictos y no podrán acceder a repositorios privados.")

    def _make_request(self, endpoint: str, raw_url: bool = False) -> Optional[Dict[str, Any]]:
        """
        Función: `_make_request`
        Descripción: Realiza una solicitud HTTP genérica a la API de GitHub.
        Uso: Método interno para todas las interacciones con la API.
        Args:
            endpoint (str): La ruta del endpoint de la API (ej. /repos/owner/repo/contents).
            raw_url (bool): Si es True, el endpoint se usa directamente como URL completa.
        Returns:
            Optional[Dict[str, Any]]: La respuesta JSON de la API, o None si hay un error.
        """
        url = endpoint if raw_url else f"{self.base_url}{endpoint}"
        try:
            response = requests.get(url, headers=self.headers, timeout=20) # Aumentado timeout
            response.raise_for_status() # Lanza una excepción para errores HTTP (4xx, 5xx)
            return response.json()
        except requests.exceptions.RequestException as e:
            print(f"Error al hacer la solicitud a GitHub ({url}): {e}")
            return None

    def get_repo_contents(self, owner: str, repo_name: str, path: str = "") -> List[Dict[str, Any]]:
        """
        Función: `get_repo_contents`
        Descripción: Obtiene la lista de contenidos (archivos y directorios) de un repositorio en una ruta específica.
        Uso: Navegación por la estructura del repositorio.
        Args:
            owner (str): Nombre del propietario del repositorio.
            repo_name (str): Nombre del repositorio.
            path (str): Ruta dentro del repositorio (ej. "src/main/java").
        Returns:
            List[Dict[str, Any]]: Una lista de objetos que describen los contenidos.
        """
        endpoint = f"/repos/{owner}/{repo_name}/contents/{path}"
        contents = self._make_request(endpoint)
        if contents and isinstance(contents, list):
            return contents
        return []

    def fetch_file_content(self, owner: str, repo_name: str, file_path: str) -> Optional[str]:
        """
        Función: `fetch_file_content`
        Descripción: Descarga el contenido raw de un archivo del repositorio.
        Uso: Obtiene el texto de los archivos de código o documentación.
        Args:
            owner (str): Nombre del propietario del repositorio.
            repo_name (str): Nombre del repositorio.
            file_path (str): Ruta completa del archivo dentro del repositorio.
        Returns:
            Optional[str]: El contenido del archivo como string decodificado, o None si hay un error.
        """
        endpoint = f"/repos/{owner}/{repo_name}/contents/{file_path}"
        file_info = self._make_request(endpoint)
        if file_info and file_info.get("type") == "file":
            if file_info.get("encoding") == "base64":
                try:
                    decoded_content = base64.b64decode(file_info["content"]).decode('utf-8')
                    return decoded_content
                except Exception as e:
                    print(f"Error al decodificar contenido de {file_path}: {e}")
            elif file_info.get("download_url"):
                # Para archivos grandes que GitHub puede no codificar en base64
                try:
                    response = requests.get(file_info["download_url"], headers=self.headers, timeout=30) # Aumentado timeout
                    response.raise_for_status()
                    return response.text
                except requests.exceptions.RequestException as e:
                    print(f"Error al descargar contenido raw de {file_path}: {e}")
        return None

    def get_repo_info(self, owner: str, repo_name: str) -> Optional[Dict[str, Any]]:
        """
        Función: `get_repo_info`
        Descripción: Obtiene información básica del repositorio (estrellas, forks, descripción, etc.).
        Uso: Recopila metadatos del repositorio para el `EpistemicProfile` y la `technical_documentation`.
        Args:
            owner (str): Nombre del propietario del repositorio.
            repo_name (str): Nombre del repositorio.
        Returns:
            Optional[Dict[str, Any]]: Un diccionario con la información del repositorio, o None.
        """
        endpoint = f"/repos/{owner}/{repo_name}"
        return self._make_request(endpoint)

    def extract_owner_repo_from_url(self, repo_url: str) -> Optional[Tuple[str, str]]:
        """
        Función: `extract_owner_repo_from_url`
        Descripción: Extrae el propietario y el nombre del repositorio de una URL de GitHub.
        Uso: Identifica la URL de GitHub en la consulta del usuario.
        Args:
            repo_url (str): La URL completa del repositorio de GitHub.
        Returns:
            Optional[Tuple[str, str]]: Una tupla (owner, repo_name), o None si la URL no coincide.
        """
        # Limpiar la URL de caracteres finales no deseados como paréntesis y comas
        cleaned_url = repo_url.strip().rstrip(',)').rstrip('/') 

        match = re.search(r'github\.com/([^/]+)/([^/]+)(?:\.git)?', cleaned_url)
        if match:
            return match.group(1), match.group(2)
        return None

    # Las funciones get_readme_content, get_license_content, etc.,
    # ya no son estrictamente necesarias como métodos públicos aquí porque
    # _fetch_repo_contents_recursively en gemini_adapter ya las maneja
    # de forma más general a través de `fetch_file_content`.
    # Se mantienen como ejemplo si se quisiera un acceso directo individual.

# --- Ejemplo de uso (para pruebas locales, no se ejecuta en la operación normal del LLM) ---
if __name__ == "__main__":
    # Asegúrate de tener una variable de entorno GITHUB_TOKEN configurada
    # export GITHUB_TOKEN="tu_token_aqui"

    client = GitHubClient()

    # Ejemplo de URL de repositorio
    repo_url = "https://github.com/Rgxnz/AppAutomocion" # Un repo público popular

    owner_repo = client.extract_owner_repo_from_url(repo_url)
    if owner_repo:
        owner, repo_name = owner_repo
        print(f"Propietario: {owner}, Repositorio: {repo_name}")

        repo_info = client.get_repo_info(owner, repo_name)
        if repo_info:
            print(f"Descripción: {repo_info.get('description', 'N/A')}")
            print(f"Estrellas: {repo_info.get('stargazers_count', 0)}")

        # Ejemplo de obtener un archivo específico
        file_path_example = "pubspec.yaml"
        file_content = client.fetch_file_content(owner, repo_name, file_path_example)
        if file_content:
            print(f"\n--- Contenido de {file_path_example} ({len(file_content)} caracteres) ---\n{file_content[:500]}...\n")
        else:
            print(f"\nNo se pudo obtener el contenido de {file_path_example}.")

    else:
        print(f"No se pudo extraer propietario/repositorio de la URL: {repo_url}")
