"""Degen UART and Quartus API.
Set DEGEN_PROJECT_DIR to the absolute directory containing top.qpf and
build_config.tcl, or keep them beside this module. Builds share output_files
so run them sequentially. Only UART writes require pyserial.
"""

import argparse
import os
import platform
import re
import shutil
import subprocess
import time
from pathlib import Path

"""
    format: (n (NUM_WAVELENGTHS), ne (NUM_ELEMENTS),
             us (US_PULSES), pa (PA_PULSES))
    [USER TIP] => to trigger just ONE wavelength:
        - Set n = 3 (NUM_WAVELENGTHS to 3)
        - Set the bitmask of the defined pulse to 3'b111
          (trigger for all PA pulses)
"""

CONFIGS = (
    (3, 64, 3, 50),
    (3, 64, 750, 50),
    (2, 64, 3, 50),
    (2, 64, 750, 50),
    (3, 64, 1000, 100),
)

# ---------------- Project configuration ----------------


def _project_dir(path):
    if path is None:
        path = os.environ.get("DEGEN_PROJECT_DIR") or Path(__file__).resolve().parent
    return Path(path).expanduser().resolve()


def _tool(name):
    executable = shutil.which(name)

    if not executable:
        raise FileNotFoundError(f"{name} not found on PATH")
    return str(Path(executable).absolute())


def _bitstream(root, n, num_elements, us_pulses, pa_pulses):
    values = n, num_elements, us_pulses, pa_pulses

    if any(type(v) is not int or v < 0 for v in values) or not n or not num_elements:
        raise ValueError(
            "Expected positive integer lane and element counts "
            "and nonnegative integer pulse counts"
        )
    return (
        root
        / "bitstreams"
        / (f"degen_{n}n_{num_elements}el_" f"{us_pulses}us_{pa_pulses}pa.sof")
    )


# ---------------- Bitstream compilation ----------------


def compile_bitstream(n, num_elements, us_pulses, pa_pulses, *, project_dir=None):
    """Build the Quartus project and archive the generated SOF."""
    root = _project_dir(project_dir)
    config = n, num_elements, us_pulses, pa_pulses
    target = _bitstream(root, *config)
    script = root / "build_config.tcl"

    if not script.is_file():
        raise FileNotFoundError(
            f"Missing {script}. " "Set DEGEN_PROJECT_DIR to your Quartus project."
        )
    output = root / "output_files" / "top.sof"
    previous = output.stat() if output.is_file() else None
    print(f"[DEGEN] Compiling {target.name}...", flush=True)
    subprocess.run(
        [_tool("quartus_sh"), "-t", script.name, "top", *map(str, config)],
        cwd=root,
        check=True,
    )

    if not output.is_file():
        raise FileNotFoundError(output)
    current = output.stat()

    # Prevent archiving an unchanged bitstream from a previous build
    if previous and (previous.st_ino, previous.st_mtime_ns, previous.st_size) == (
        current.st_ino,
        current.st_mtime_ns,
        current.st_size,
    ):
        raise RuntimeError(
            f"Quartus left {output} unchanged. " "Refusing to archive a stale build."
        )
    target.parent.mkdir(exist_ok=True)
    shutil.copy2(output, target)
    print(f"[DEGEN] Successfully generated {target.name}", flush=True)
    return target


def compile_all(configs=CONFIGS, *, project_dir=None):
    """Compile all configurations sequentially."""
    return [compile_bitstream(*cfg, project_dir=project_dir) for cfg in configs]


# ---------------- JTAG configuration ----------------


def _check_jtag(cable=1):
    """Check whether the selected JTAG chain contains the DE0-Nano."""
    try:
        result = subprocess.run(
            [_tool("jtagconfig")], capture_output=True, text=True, timeout=10
        )
    except subprocess.TimeoutExpired:
        print("[DEGEN] JTAG detection timed out.", flush=True)
        return False
    output = result.stdout + result.stderr
    print(output.strip(), flush=True)

    if result.returncode != 0:
        return False

    # Extract individual JTAG cable sections
    chains = re.finditer(
        r"^(\d+)\)\s*([^\n]*)\n(.*?)(?=^\d+\)|\Z)", output, re.MULTILINE | re.DOTALL
    )

    for chain in chains:
        cable_index = chain.group(1)
        cable_name = chain.group(2).strip()
        devices = chain.group(3)

        # Support cable index or full cable name
        if str(cable) not in (cable_index, cable_name):
            continue

        if "broken" in devices.lower():
            print("[DEGEN] JTAG chain broken.", flush=True)
            return False

        if "unable" in devices.lower():
            print("[DEGEN] Unable to read device chain.", flush=True)
            return False

        # DE0-Nano Cyclone IV EP4CE22
        if "EP4CE22" in devices.upper():
            print("[DEGEN] EP4CE22 successfully detected.", flush=True)
            return True
    return False


def _recover_jtag(cable=1, retries=3, delay=2):
    """
    Restart the current user's JTAG daemon and retry device discovery.
    Linux only. This may interrupt other JTAG sessions owned by
    the same user.
    """
    if platform.system() != "Linux":
        raise RuntimeError("Automatic JTAG daemon recovery is supported on Linux only.")
    print("[DEGEN] Restarting JTAG daemon...", flush=True)

    # Terminate only jtagd processes owned by the current user
    result = subprocess.run(
        [_tool("pkill"), "-u", str(os.geteuid()), "-x", "jtagd"], timeout=5
    )

    # pkill returns 1 when no matching process was found
    if result.returncode not in (0, 1):
        raise RuntimeError("Unable to terminate JTAG daemon.")
    time.sleep(delay)

    # jtagconfig requests JTAG server startup and device discovery
    for attempt in range(1, retries + 1):
        print(f"[DEGEN] JTAG detection attempt {attempt}/{retries}", flush=True)

        if _check_jtag(cable):
            print("[DEGEN] JTAG recovery successful.", flush=True)
            return True

        if attempt < retries:
            time.sleep(delay)
    raise RuntimeError(
        "Unable to detect DE0-Nano after JTAG recovery. "
        "Check FPGA power, USB-Blaster connection and permissions."
    )


# ---------------- FPGA programming ----------------


def program_fpga(
    n,
    num_elements,
    us_pulses,
    pa_pulses,
    *,
    cable=1,
    project_dir=None,
    recover_jtag=False,
):
    """
    Program an existing SOF over JTAG.
    Optionally recover from JTAG detection failures on Linux.
    Never starts a compilation.
    """
    root = _project_dir(project_dir)
    bitstream = _bitstream(root, n, num_elements, us_pulses, pa_pulses)

    if not bitstream.is_file():
        raise FileNotFoundError(f"[DEGEN] Bitstream not found: {bitstream}")
    quartus_pgm = _tool("quartus_pgm")

    # ---------------- JTAG detection ----------------
    print("[DEGEN] Checking JTAG connection...", flush=True)

    if not _check_jtag(cable):
        if recover_jtag:
            _recover_jtag(cable)
        else:
            raise RuntimeError(
                "FPGA not detected. Check JTAG connection "
                "or enable recover_jtag=True."
            )

    # ---------------- Programming ----------------
    print(f"[DEGEN] Programming {bitstream.name}...", flush=True)
    cmd = [quartus_pgm, "-c", str(cable), "-m", "JTAG", "-o", f"p;{bitstream}"]

    try:
        subprocess.run(cmd, check=True, timeout=30)
    except subprocess.TimeoutExpired as exc:
        raise RuntimeError(
            "[DEGEN] FPGA programming timed out after 30 seconds."
        ) from exc
    except subprocess.CalledProcessError as exc:
        raise RuntimeError(
            f"[DEGEN] FPGA programming failed " f"with exit code {exc.returncode}."
        ) from exc
    print("[DEGEN] FPGA programmed successfully.", flush=True)
    return bitstream


# ---------------- UART configuration ----------------


def _write(port, baud, *packets):
    import serial

    with serial.Serial(port, baud, timeout=1) as ser:
        for packet in packets:
            if ser.write(packet) != len(packet):
                raise OSError("Incomplete UART packet write")
        ser.flush()


# ---------------- Pulse configuration ----------------


class Pulse:
    """Pulse timing in seconds, clock frequency in Hz."""

    # Values map to register addresses on FPGA
    tX_values = {
        "A": 0b0000,
        "B": 0b0010,
        "C": 0b0100,
        "D": 0b0110,
        "E": 0b1000,
        "F": 0b1010,
    }
    VALID_PAIRS = ("AB", "CD", "EF")

    def __init__(self, pair, start_t, stop_t, clk):
        if pair not in self.VALID_PAIRS:
            raise ValueError("pair must be AB, CD, or EF")
        self.pair = pair
        self.start_t = start_t
        self.stop_t = stop_t
        self.clk = clk

    def assign_tX(self):
        return (self.tX_values[self.pair[0]], self.tX_values[self.pair[1]])

    def calculate_raw_delay(self):
        """Convert pulse timing into FPGA clock cycles."""
        if self.clk <= 0 or not 0 <= self.start_t < self.stop_t:
            raise ValueError("Require clk > 0 and 0 <= start_t < stop_t")
        start = round(self.start_t * self.clk)
        stop = round(self.stop_t * self.clk)

        # Lower 20 bits represent delay information
        if not 0 <= start < stop < (1 << 20):
            raise ValueError(
                "Pulse edges must round to distinct " "unsigned 20-bit cycle counts"
            )
        return start, stop

    def encode_delays(self):
        start, stop = self.calculate_raw_delay()
        a, b = self.assign_tX()

        # Upper 4 bits contain register metadata
        # Lower 20 bits contain delay information
        return ((a << 20) | start, (b << 20) | stop)

    def print_encoding(self):
        for i, word in enumerate(self.encode_delays(), 1):
            print(f"tX{i} (bin): {word:024b}  " f"(hex): {word:#08x}")

    def convert2bytes(self):
        a, b = self.encode_delays()
        return (a.to_bytes(3, "big"), b.to_bytes(3, "big"))

    def write(self, serial_port: str, baud_rate: int = 115200):
        _write(serial_port, baud_rate, *self.convert2bytes())


# ---------------- Bitmask configuration ----------------


class Bitmask:
    tX_values = {"AB": 0b0010, "CD": 0b0100, "EF": 0b1000}

    def __init__(self, bitmask, pair):
        if pair not in self.tX_values:
            raise ValueError("pair must be AB, CD, or EF")
        self.pair = pair
        self.update_bitmask(bitmask)

    def tX_assigned(self):
        # Set is_bitmask = 1
        return self.tX_values[self.pair] | 1

    def update_bitmask(self, new_bitmask: int):
        if not isinstance(new_bitmask, int) or not 0 <= new_bitmask < (1 << 20):
            raise ValueError("Bitmask must fit in 20 unsigned bits")
        self.bitmask = new_bitmask

    def encode_bitmask(self):
        return (self.tX_assigned() << 20) | self.bitmask

    def convert2bytes(self):
        return self.encode_bitmask().to_bytes(3, "big")

    def write(self, serial_port: str, baud_rate: int = 115200):
        _write(serial_port, baud_rate, self.convert2bytes())


# ---------------- Degen device API ----------------


class Degen:
    """
    One device per serial connection.
    The serial port opens on the first valid UART write.
    Programming uses JTAG.
    Set clk to the actual FPGA delay counter frequency in Hz.
    All pulse times are specified in seconds.
    """

    def __init__(
        self,
        port: str,
        baud: int = 115200,
        clk: float = 100e6,
        *,
        timeout=1,
        cable=1,
        project_dir=None,
    ):
        if clk <= 0 or baud <= 0:
            raise ValueError("clk and baud must be positive")
        self.port = port
        self.baud = baud
        self.clk = clk
        self.timeout = timeout
        self.cable = cable
        self.project_dir = _project_dir(project_dir)
        self._serial = None
        self._closed = False

    def _check_open(self):
        if self._closed:
            raise RuntimeError("Degen device is closed")

    def __enter__(self):
        self._check_open()
        return self

    def __exit__(self, exc_type, exc_value, traceback):
        self.close()

    def close(self):
        """Release the UART connection. Safe to call multiple times."""
        if self._serial is not None:
            self._serial.close()
            self._serial = None
        self._closed = True

    def _send(self, *packets):
        self._check_open()

        # Open serial connection on first UART write
        if self._serial is None:
            import serial

            self._serial = serial.Serial(self.port, self.baud, timeout=self.timeout)

        for packet in packets:
            if self._serial.write(packet) != len(packet):
                raise OSError("Incomplete UART packet write")
        self._serial.flush()

    def program(self, n, num_elements, us_pulses, pa_pulses, *, recover_jtag=False):
        """Load an existing bitstream over JTAG."""
        self._check_open()
        return program_fpga(
            n,
            num_elements,
            us_pulses,
            pa_pulses,
            cable=self.cable,
            project_dir=self.project_dir,
            recover_jtag=recover_jtag,
        )

    def set_pulse(self, pair, start_t, stop_t):
        """Send both pulse edges for AB, CD or EF."""
        self._send(*Pulse(pair, start_t, stop_t, self.clk).convert2bytes())

    def set_bitmask(self, pair, bitmask):
        """Write the trigger bitmask for AB, CD or EF."""
        self._send(Bitmask(bitmask, pair).convert2bytes())


# ---------------- Command-line interface ----------------

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Program an existing Degen bitstream")

    for field in ("n", "num_elements", "us_pulses", "pa_pulses"):
        parser.add_argument(field, type=int)
    parser.add_argument("--project-dir")
    parser.add_argument("--cable", default="1")
    parser.add_argument(
        "--recover-jtag",
        action="store_true",
        help="Attempt automatic JTAG daemon recovery on Linux",
    )
    program_fpga(**vars(parser.parse_args()))
