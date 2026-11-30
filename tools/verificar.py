"""
Verificacion completa en un solo comando, con salida minima:
    py verificar.py            -> ruff + sintaxis JS + pruebas
    py verificar.py --rapido   -> sin las pruebas de interfaz (Playwright)

Si todo pasa imprime UNA linea. Si algo falla, imprime solo lo que fallo (recortado).
"""
import glob
import os
import subprocess
import sys
import time

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
MAX_LINEAS = 40


def correr(cmd):
    r = subprocess.run(cmd, cwd=RAIZ, capture_output=True, text=True, encoding="utf-8", errors="replace")
    return r.returncode, (r.stdout + r.stderr).strip()


def recortar(texto):
    lineas = texto.splitlines()
    if len(lineas) <= MAX_LINEAS:
        return texto
    return "\n".join(lineas[:10] + [f"... ({len(lineas) - MAX_LINEAS} lineas omitidas) ..."] + lineas[-(MAX_LINEAS - 10):])


def main():
    rapido = "--rapido" in sys.argv
    t0 = time.time()
    fallos, resumen = [], []

    codigo, salida = correr([sys.executable, "-m", "ruff", "check", ".", "--output-format", "concise"])
    resumen.append("ruff OK" if codigo == 0 else "ruff FALLA")
    if codigo:
        fallos.append(("ruff", salida))

    js = sorted(glob.glob(os.path.join(RAIZ, "web", "js", "*.js")))
    malos = []
    for f in js:
        c, s = correr(["node", "--check", f])
        if c:
            malos.append(s)
    resumen.append(f"js OK ({len(js)})" if not malos else "js FALLA")
    if malos:
        fallos.append(("js", "\n".join(malos)))

    cmd = [sys.executable, "-m", "pytest", "--tb=short", "-p", "no:cacheprovider"]   # -q ya viene de pyproject
    if rapido:
        cmd += ["--ignore", os.path.join("tests", "test_interfaz.py")]
    codigo, salida = correr(cmd)
    ultima = salida.splitlines()[-1] if salida else "sin salida"
    resumen.append(f"pytest: {ultima.strip()}")
    if codigo:
        fallos.append(("pytest", salida))

    print(" | ".join(resumen) + f" | {time.time() - t0:.0f}s")
    for nombre, salida in fallos:
        print(f"\n=== {nombre} ===\n{recortar(salida)}")
    sys.exit(1 if fallos else 0)


if __name__ == "__main__":
    main()
