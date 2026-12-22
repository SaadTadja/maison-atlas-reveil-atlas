# Exécute le notebook et produit l'export HTML
import sys, nbformat
from pathlib import Path
from nbclient import NotebookClient
from nbconvert import HTMLExporter

root = Path(__file__).resolve().parents[1]
nb_path = root / "notebooks" / "G3_notebook.ipynb"
nb = nbformat.read(nb_path, as_version=4)
NotebookClient(nb, timeout=900, kernel_name="python3", resources={"metadata": {"path": str(root / "notebooks")}}).execute()
nbformat.write(nb, nb_path)
html, _ = HTMLExporter().from_notebook_node(nb)
(root / "reports" / "G3_notebook.html").write_text(html, encoding="utf-8")
print("exécuté + HTML")
