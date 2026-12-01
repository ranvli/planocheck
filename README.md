# PlanoCheck

Código de apoyo para la tesis de la **Maestría en Ingeniería del Software con énfasis en Inteligencia Artificial** de la Universidad CENFOTEC. El trabajo se enmarca en **inteligencia artificial y aprendizaje automático (AI/ML)**.

**Ing. Randall Vargas Li**

PlanoCheck reúne el demostrador y el piloto OCR de PIA-01 sobre la consistencia entre planos de ensamblaje, sus listas internas de piezas y las listas de materiales externas (BOM).

## Qué puedes ejecutar

| Archivo | Función |
| --- | --- |
| `demostrador/generate.py` | Genera 15 paquetes esquemáticos de tres ensamblajes con plano, BOM y referencias de desarrollo. |
| `run_ocr_pilot.py` | Rasteriza la primera página y ejecuta Tesseract tres veces por paquete. Registra TSV, hashes, tiempo y memoria. |
| `analyze_diagnostic.py` | Coteja los casos controlados y audita los campos recuperados por el OCR. |
| `audit_hdrm.py` | Coteja ocho regiones de referencia del plano HDRM con los tokens OCR y las filas de su BOM. |

## Ejecutar el piloto controlado

Instala Python 3.12 y Tesseract con el idioma `eng`. La evidencia de PIA-01 se produjo con Tesseract 5.5.0. Comprueba `tesseract --version` y `tesseract --list-langs` antes de comenzar.

```text
python -m venv .venv
```

Activa el entorno con `.venv\Scripts\Activate.ps1` en PowerShell o `source .venv/bin/activate` en Bash. En Windows también puedes usar `.venv\Scripts\python.exe` en lugar de `python`.

```text
python -m pip install -r requirements.txt
python demostrador/generate.py
python run_ocr_pilot.py
python analyze_diagnostic.py
```

Las 45 corridas quedan en `results/controlado/`. El contraste se escribe en `diagnostico/`. El proceso usa CPU y trabaja con archivos locales.

## Alcance de PIA-01

Los 15 paquetes se usaron para desarrollo y diagnóstico. Las regiones de referencia se aplican después de ejecutar el OCR para auditar los campos. Los resultados del piloto describen recuperación de texto y discrepancias controladas. La comparación de detectores, la inferencia multimodal y la evaluación sobre una muestra reservada se planifican para PIA-02.

Consulta [reproducibilidad](docs/reproducibilidad.md) para ejecutar el caso abierto HDRM, revisar la procedencia y reproducir el contraste desde los registros históricos. Para citar el código, usa `CITATION.cff` e identifica el commit utilizado. Los scripts de partida y su adaptación contaron con asistencia de Codex.
