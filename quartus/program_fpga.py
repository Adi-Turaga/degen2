import subprocess
from pathlib import Path

# # C:\intelFPGA_standard\24.1std\quartus\bin64

QUARTUS_PGM = Path(
    r"C:\intelFPGA_standard\24.1std\quartus\bin64\quartus_pgm.exe"
)

BITSTREAM_DIR = Path(__file__).resolve().parent / "bitstreams"


def program_fpga(n, num_elements, us_pulses, pa_pulses):

    bitstream = BITSTREAM_DIR / (
        f"degen_{n}n_{num_elements}el_"
        f"{us_pulses}us_{pa_pulses}pa.sof"
    )

    if not bitstream.is_file():
        raise FileNotFoundError(bitstream)

    subprocess.run([
        str(QUARTUS_PGM),
        "-c", "1",
        "-m", "JTAG",
        "-o", f"p;{bitstream}"
    ], check=True)

    print(f"Successfully programmed {bitstream.name}")

if __name__ == "__main__":
    import argparse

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