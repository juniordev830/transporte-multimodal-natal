"""Benchmark CLI local com cenários sintéticos de até quatro modos."""
import json
from pathlib import Path
from statistics import median
import subprocess
import sys
from time import perf_counter

APP = Path(__file__).with_name("app.py")

if __name__ == "__main__":
    for n, size in ((1, 128), (4, 1024), (4, 1_000_000)):
        data = {"modos": [dict(modo=m, minutos=i+1, custo=i)
                          for i, m in enumerate(("carro", "a-pe", "bicicleta", "onibus")[:n])]}
        raw = json.dumps(data).encode().ljust(size, b" ")
        assert len(raw) == size
        tempos = []
        for _ in range(7):
            inicio = perf_counter()
            r = subprocess.run([sys.executable, str(APP), "-", "--sem-links", "--csv"],
                               input=raw, capture_output=True, check=True, timeout=10)
            tempos.append((perf_counter() - inicio)*1000)
            assert len(r.stdout.splitlines()) == n+1
        print(f"{n} modos, {size} bytes, mediana {median(tempos):.2f} ms")
