from setuptools import setup, find_packages

setup(
    name="ai-file-manager",
    version="1.0.0",
    description="AI-powered multi-agent file manager for Windows",
    author="AI File Manager Team",
    python_requires=">=3.11",
    packages=find_packages(where="src"),
    package_dir={"": "src"},
    install_requires=[
        "PySide6>=6.5.0",
        "ollama>=0.3.0",
        "httpx>=0.27.0",
        "send2trash>=1.8.0",
        "psutil>=5.9.0",
        "PyYAML>=6.0",
        "loguru>=0.7.0",
        "py7zr>=0.21.0",
    ],
    entry_points={
        "console_scripts": [
            "ai-file-manager=main:main",
        ],
    },
)
