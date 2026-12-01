# Reproducibilidad

Código de apoyo para la tesis de maestría en Ingeniería del Software del **Ing. Randall Vargas Li**, Universidad CENFOTEC. Área de inteligencia artificial y aprendizaje automático (AI/ML).

## Piloto y contraste controlado

El generador conserva los casos C0001 a C0015, la revisión R00 y la generación determinista de PDF. El piloto usa la página 1 a 300 dpi en escala de grises, Tesseract `eng`, modo de segmentación 11, un hilo y tres corridas. Guarda la huella del PDF, de cada TSV y, cuando puede localizarlo, del archivo `eng.traineddata`.

Las salidas de una corrida nueva dependen de Tesseract, sus datos de idioma y el equipo. Si necesitas cotejar las cifras exactas del apartado 4.4, extrae por separado el paquete de evidencia v2.1 identificado en el anexo E de la tesis y ejecuta lo siguiente con sus PDF y TSV originales.

```text
python analyze_diagnostic.py --data-dir RUTA_V21/demostrador/data --results-dir RUTA_V21/results --output-dir diagnostico/historico
```

Las etiquetas de generación conservan R1 y R2 como identificadores históricos. El contraste del capítulo 4 distingue R1a y R1b al comprobar los dos sentidos de la relación gráfica. Las anotaciones y los manifiestos se usan en el análisis posterior al OCR.

## Caso real abierto HDRM

TakeMe2Space publica el plano `RMH Assembly diagram.pdf` y la lista `HDRM-BOM.xlsx` en [su repositorio HDRM](https://github.com/tm2space/HDRM), bajo la licencia que se indica en esa fuente. Usa los originales de la instantánea `7bd5d672526b2802adbeeb8038bc95281aa6ba2d`, identificada en el anexo G, o los originales archivados en el suplemento de evidencia HDRM v2.2.

Coloca el PDF como `data/hdrm/HDRM/plano.pdf` y el Excel como `data/hdrm/HDRM/BOM.xlsx`. Ejecuta el piloto y la auditoría por separado de los datos controlados.

```text
python run_ocr_pilot.py --data-dir data/hdrm --output-dir results/hdrm
python audit_hdrm.py --bom data/hdrm/HDRM/BOM.xlsx --tsv results/hdrm/HDRM_r1.tsv
```

La auditoría escribe `audit_hdrm.json`, `I2_HDRM_codes.csv` y `BOM_normalized.csv` en `results/hdrm/auditoria/`. Para el cotejo histórico, apunta `--tsv` al `results/HDRM_r1.tsv` del suplemento v2.2. Los recortes de la auditoría se definieron para la página 1 de la fuente archivada. En HDRM el campo `part_numbers_observed` del registro de corridas mantiene el patrón del demostrador; los códigos de HDRM se examinan en `audit_hdrm.json`.

Si Tesseract no está en el PATH, usa `--tesseract` con la ruta a su ejecutable y, si corresponde, `--tessdata-dir` con la carpeta que contiene `eng.traineddata`.

## Procedencia

| Fuente de PIA-01 | Código de partida | SHA-256 del ZIP de evidencia |
| --- | --- | --- |
| Demostrador v1 | `generate.py` | `2a985bcdc05b3b35644df537e959f397d9fad3cb1724d70bf7b1b16c3e859f3a` |
| Piloto controlado v2.1 | `run_ocr_pilot.py`, `analyze_diagnostic.py` | `fd9c438fba907eead9ee8fcc14c2bd240aaa1424f2761ed4fabcdcd731c7a8b4` |
| Suplemento HDRM v2.2 | `audit_hdrm.py` | `434c1c05a72c81e738dc42dcc2c7098580c38978fa5d7f7e9da2c9fe1cd091db` |

Esta copia agrega opciones de ruta y compatibilidad con Windows y Linux. Los ZIP históricos conservan sus scripts y registros originales. Antes de redistribuir insumos de terceros, consulta la licencia de la fuente correspondiente.
