"""Open Liveview: abre la app.  Uso:  python open_liveview.py [--simulada] [--navegador] ...

La app vive en app/ (ventana, servidor local, secuencias) y lo que habla con la camara en camera/.
"""
import os
import runpy
import sys

RAIZ = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [os.path.join(RAIZ, "app"), os.path.join(RAIZ, "camera")]
runpy.run_path(os.path.join(RAIZ, "app", "guia_aurea_app.py"), run_name="__main__")
