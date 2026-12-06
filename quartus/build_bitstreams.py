import subprocess
import shutil
import platform
from pathlib import Path

# Automatically detect OS
OS = platform.system()

if OS not in ("Windows", "Linux"):
    raise OSError(f"Unsupported operating system: {OS}")

# Locate Quartus executables on PATH
QUARTUS_SH = shutil.which("quartus_sh")
QUARTUS_PGM = shutil.which("quartus_pgm")

if QUARTUS_SH is None:
    raise FileNotFoundError("quartus_sh not found on PATH")

# Project paths
BASE_DIR = Path(__file__).resolve().parent
BITSTREAM_DIR = BASE_DIR / "bitstreams"
OUTPUT_DIR = BASE_DIR / "output_files"

PROJECT = "top"

# N, NUM_ELEMENTS, US_PULSES, PA_PULSES
CONFIGS = [
    (3, 64, 3, 50),
    (3, 64, 750, 50),
    (2, 64, 3, 50),
    (2, 64, 750, 50),
    (3, 64, 1000, 100)
]

BITSTREAM_DIR.mkdir(exist_ok=True)

for n, ne, us, pa in CONFIGS:

    name = f"degen_{n}n_{ne}el_{us}us_{pa}pa"

    print(f"Compiling {name}...")

    subprocess.run([
        QUARTUS_SH,
        "-t", "build_config.tcl",
        PROJECT,
        str(n),
        str(ne),
        str(us),
        str(pa)
    ], cwd=BASE_DIR, check=True)

    shutil.copy2(
        OUTPUT_DIR / f"{PROJECT}.sof",
        BITSTREAM_DIR / f"{name}.sof"
    )

    print(f"Successfully generated {name}.sof")

print("All bitstreams generated successfully.")