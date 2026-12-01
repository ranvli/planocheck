"""Ejecuta el piloto OCR de la primera página y registra sus mediciones."""

import argparse
import csv
import hashlib
import json
import os
import platform
import re
import statistics
import subprocess
import time
from pathlib import Path

import fitz
import psutil


ROOT = Path(__file__).resolve().parent
DPI = 300
PSM = 11
LANGUAGE = "eng"
REPETITIONS = 3


def sha256(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def write_json(path, value):
    path.write_text(json.dumps(value, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def read_optional(path):
    try:
        return Path(path).read_text(encoding="utf-8").strip()
    except OSError:
        return None


def tesseract_info(command, tessdata_dir):
    options = ["--tessdata-dir", str(tessdata_dir)] if tessdata_dir else []
    version = subprocess.run([command, "--version"], capture_output=True, text=True, check=True)
    languages = subprocess.run([command, "--list-langs", *options], capture_output=True, text=True, check=True)
    language_output = languages.stdout + "\n" + languages.stderr
    if LANGUAGE not in {line.strip() for line in language_output.splitlines()}:
        raise ValueError(f"Tesseract requiere el idioma {LANGUAGE}. Revise --tessdata-dir.")
    match = re.search(r'List of available languages in "([^"]+)"', language_output)
    location = tessdata_dir or (Path(match.group(1)) if match else None)
    training_file = location / f"{LANGUAGE}.traineddata" if location else None
    return options, version.stdout.splitlines()[0], sha256(training_file) if training_file and training_file.is_file() else None


def run_case(pdf, package_id, repetition, output, command, options):
    image = output / "input.png"
    stem = output / f"{package_id}_r{repetition}"
    tsv = stem.with_suffix(".tsv")
    start = time.perf_counter_ns()
    with fitz.open(pdf) as doc:
        doc[0].get_pixmap(dpi=DPI, colorspace=fitz.csGRAY).save(image)
    peak_rss = 0
    with tsv.open("wb") as stdout, stem.with_suffix(".stderr").open("wb") as stderr:
        args = [command, str(image), "stdout", *options, "-l", LANGUAGE, "--psm", str(PSM), "tsv"]
        with subprocess.Popen(args, stdout=stdout, stderr=stderr, env={**os.environ, "OMP_THREAD_LIMIT": "1"}) as proc:
            while proc.poll() is None:
                try:
                    peak_rss = max(peak_rss, psutil.Process(proc.pid).memory_info().rss)
                except psutil.NoSuchProcess:
                    pass
                time.sleep(0.01)
            exit_code = proc.returncode
    seconds = (time.perf_counter_ns() - start) / 1e9
    with tsv.open(encoding="utf-8", newline="") as handle:
        tokens = [row["text"] for row in csv.DictReader(handle, delimiter="\t") if row.get("text", "").strip()]
    recognized = " ".join(tokens)
    if repetition == 1:
        (output / f"{package_id}.txt").write_text(recognized, encoding="utf-8")
    result = {
        "package_id": package_id,
        "repetition": repetition,
        "seconds": seconds,
        "max_rss_kib": peak_rss / 1024,
        "exit_code": exit_code,
        "tokens": len(tokens),
        "part_numbers_observed": sorted(set(re.findall(r"A\d{2}-P\d{3}", recognized))),
        "ocr_text_sha256": sha256(tsv),
        "pdf_sha256": sha256(pdf),
    }
    print(json.dumps(result), flush=True)
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--data-dir", type=Path, default=ROOT / "demostrador/data",
                        help="directorio con una carpeta por caso y un plano.pdf por carpeta")
    parser.add_argument("--output-dir", type=Path, default=ROOT / "results/controlado")
    parser.add_argument("--tesseract", default="tesseract", help="ejecutable en PATH o ruta completa")
    parser.add_argument("--tessdata-dir", type=Path, help="directorio del archivo eng.traineddata")
    args = parser.parse_args()
    pdfs = sorted(args.data_dir.glob("*/plano.pdf"))
    if not pdfs:
        parser.error(f"no se hallaron archivos */plano.pdf dentro de {args.data_dir}")
    try:
        options, version, traineddata_hash = tesseract_info(args.tesseract, args.tessdata_dir)
    except (OSError, ValueError, subprocess.CalledProcessError) as error:
        parser.error(f"no se pudo iniciar Tesseract: {error}")

    out = args.output_dir
    out.mkdir(parents=True, exist_ok=True)
    cpu = read_optional("/proc/cpuinfo") or ""
    model = next((line.split(":", 1)[1].strip() for line in cpu.splitlines()
                  if line.startswith("model name")), platform.processor())
    write_json(out / "environment.json", {
        "os": platform.platform(),
        "python": platform.python_version(),
        "pymupdf": fitz.VersionBind,
        "cpu_model": model,
        "logical_cpus_visible": os.cpu_count(),
        "cpu_max": read_optional("/sys/fs/cgroup/cpu.max"),
        "memory_max": read_optional("/sys/fs/cgroup/memory.max"),
        "gpu_used": False,
        "tesseract": version,
        "eng_traineddata_sha256": traineddata_hash,
        "language": LANGUAGE,
        "dpi": DPI,
        "psm": PSM,
        "omp_thread_limit": 1,
        "repetitions": REPETITIONS,
        "time_scope": "Apertura, rasterización, PNG y ejecución de OCR hasta la salida del proceso.",
        "memory_scope": "Máximo RSS observado de Tesseract, muestreado cada 10 ms.",
        "input_scope": "Solo la primera página del PDF rasterizada, sin referencias ni anotaciones.",
        "purpose": "Piloto de extracción para desarrollo. No es una evaluación del detector.",
    })
    runs = [run_case(pdf, pdf.parent.name, rep, out, args.tesseract, options)
            for pdf in pdfs for rep in range(1, REPETITIONS + 1)]
    with (out / "runs.csv").open("w", newline="", encoding="utf-8") as handle:
        columns = ["package_id", "repetition", "seconds", "max_rss_kib", "exit_code",
                   "tokens", "pdf_sha256", "ocr_text_sha256"]
        writer = csv.DictWriter(handle, fieldnames=columns, extrasaction="ignore")
        writer.writeheader()
        writer.writerows(runs)
    write_json(out / "runs.json", runs)
    times = [item["seconds"] for item in runs]
    summary = {
        "runs": len(runs),
        "packages": len(pdfs),
        "all_exit_zero": all(item["exit_code"] == 0 for item in runs),
        "seconds_mean": statistics.mean(times),
        "seconds_median": statistics.median(times),
        "seconds_min": min(times),
        "seconds_max": max(times),
        "max_rss_mib": max(item["max_rss_kib"] for item in runs) / 1024,
        "stable_tsv_all_repetitions": all(
            len({item["ocr_text_sha256"] for item in runs if item["package_id"] == pdf.parent.name}) == 1
            for pdf in pdfs
        ),
        "prototype_precision_recall_f1": None,
        "human_independent_annotation": False,
    }
    write_json(out / "summary.json", summary)
    print(json.dumps(summary), flush=True)
    return 0 if summary["all_exit_zero"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
