from setuptools import setup, find_packages

setup(
    name='elrs-framework',
    version='0.1.0-alpha',  # Versión inicial alfa
    description='Epistemic-Limited Reasoning System for AI Confidence Calibration',
    author='Tu Nombre o Nombre de la Empresa',
    packages=find_packages(),
    install_requires=[
        # Dependencias del motor central
        'fastapi',
        'uvicorn[standard]', 
        'pydantic',
        'requests',
        'PyGithub', # ¡NUEVO! Para el cliente de GitHub

        # Dependencia de la integración (aunque el adaptador está en "examples")
        'google-genai',
    ],
    # Si quieres ejecutar la API directamente como un script:
    entry_points={
        'console_scripts': [
            'elrs-server=api_server:main', # Requeriría una función main en api_server.py
        ],
    },
    classifiers=[
        'Development Status :: 3 - Alpha',
        'Intended Audience :: Developers',
        'Intended Audience :: Science/Research',
        'License :: OSI Approved :: MIT License', # O una licencia privada si es solo para uso interno
        'Programming Language :: Python :: 3.10',
    ],
)