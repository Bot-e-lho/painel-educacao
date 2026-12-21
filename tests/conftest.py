import sys
from pathlib import Path

# Permite "import pipeline" rodando o pytest da raiz do projeto.
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
