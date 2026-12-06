import subprocess
import platform
import shutil
import argparse
from pathlib import Path

# Automatically detect operating system
OS = platform.system()

if OS == "Windows":
    QUARTUS_PGM = shutil.which("quartus_pgm.exe")
elif OS == "Linux":
    QUARTUS_PGM = shutil.which("quartus_pgm")
else:
    raise OSError(f"Unsupported operating system: {OS}")

BITSTREAM_DIR = Path(__file__).resolve().parent / "bitstreams"


def program_fpga(n, num_elements, us_pulses, pa_pulses):

    if QUARTUS_PGM is None:
        raise FileNotFoundError(
            "quartus_pgm not found on PATH"
        )

    bitstream = BITSTREAM_DIR / (
        f"degen_{n}n_{num_elements}el_"
        f"{us_pulses}us_{pa_pulses}pa.sof"
    )

    if not bitstream.is_file():
        raise FileNotFoundError(bitstream)

    subprocess.run([
        QUARTUS_PGM,
        "-c", "1",
        "-m", "JTAG",
        "-o", f"p;{bitstream}"
    ], check=True)

    print(f"Successfully programmed {bitstream.name}")


if __name__ == "__main__":

    parser = argparse.ArgumentParser()

    parser.add_argument("n", type=int)
    parser.add_argument("num_elements", type=int)
    parser.add_argument("us_pulses", type=int)
    parser.add_argument("pa_pulses", type=int)

    args = parser.parse_args()

    program_fpga(
        args.n,
        args.num_elements,
        args.us_pulses,
        args.pa_pulses
    )