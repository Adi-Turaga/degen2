import subprocess
import shutil
from pathlib import Path

# C:\intelFPGA_standard\24.1std\quartus\bin64

QUARTUS_BIN = Path(
    r"C:\intelFPGA_standard\24.1std\quartus\bin64"
)

QUARTUS_SH = QUARTUS_BIN / "quartus_sh.exe"
QUARTUS_PGM = QUARTUS_BIN / "quartus_pgm.exe"

PROJECT = "top"

# N, NUM_ELEMENTS, US_PULSES, PA_PULSES
CONFIGS = [
    #(3, 64, 3, 20),
    #(3, 64, 750, 20),
    #(2, 64, 3, 20),
    #(2, 64, 750, 20),
    (3, 64, 1000, 100)
]

Path("bitstreams").mkdir(exist_ok=True)

for n, ne, us, pa in CONFIGS:

    name = f"degen_{n}n_{ne}el_{us}us_{pa}pa"

    print(f"Compiling {name}...")

    subprocess.run([
        str(QUARTUS_SH),
        "-t", "build_config.tcl",
        PROJECT,
        str(n),
        str(ne),
        str(us),
        str(pa)
    ], check=True)

    shutil.copy2(
        f"output_files/{PROJECT}.sof",
        f"bitstreams/{name}.sof"
    )