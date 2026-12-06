import serial
import time

class Pulse:

    # values map to register values on FPGA
    tX_values = {
        "A": 0b0000, "B": 0b0010,
        "C": 0b0100, "D": 0b0110,
        "E": 0b1000, "F": 0b1010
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
        tX1_e = self.tX_values[self.pair[0]]
        tX2_e = self.tX_values[self.pair[1]]
        return (tX1_e, tX2_e)

    def calculate_raw_delay(self):
        """
            In the RTL, delays are represented by clock cycles (function of clock frequency)
            This function calculates when the pusle should be asserted respective to clock cycles

            e.g.: t1_raw=0 and t2_raw=500: t1 is asserted immidiately and t2 is asserted after 500 cycles
        """

        assert self.start_t < self.stop_t, "[ERROR]: start time cannot be larger than stop time" 

        # calculates number of cycles as a function of time and FPGA clk frequency
        start_raw = round(self.start_t * self.clk)
        stop_raw = round(self.stop_t * self.clk)

        print(f"t{self.pair} @ {self.clk:_} Hz:")
        print('-------------------------')
        print(f"start: {start_raw} cycles\nstop: {stop_raw} cycles")

        return (start_raw, stop_raw)

    def encode_delays(self):
        start_raw, stop_raw = self.calculate_raw_delay()
        tX1_e, tX2_e = self.assign_tX()

        # pack the UART packet into the specified format
        tX1 = (tX1_e << 20) | start_raw
        tX2 = (tX2_e << 20) | stop_raw

        return (tX1, tX2)

    def print_encoding(self):
        tX1, tX2 = self.encode_delays()
        print("==================================================================")
        print(f"tX1 (bin): {tX1:024b}\t(hex): {hex(tX1)}\ntX2 (bin): {tX2:024b}\t(hex): {hex(tX2)}")
        print("==================================================================")

    def convert2bytes(self):
        """ Packs three 8-bit UART packets into a bigger packet and converts to bytes """
        tX1, tX2 = self.encode_delays()
        tX1b = tX1.to_bytes(3, byteorder="big")
        tX2b = tX2.to_bytes(3, byteorder="big")
        return tX1b, tX2b

    def write(self, serial_port: str, baud_rate: int):
        tX1b, tX2b = self.convert2bytes()
        with serial.Serial(serial_port, baud_rate, timeout=1) as ser:
            ser.write(tX1b)
            ser.write(tX2b)
            ser.flush()

class Bitmask:
    tX_values = {
        "AB": 0b0010, "CD": 0b0100, "EF": 0b1000
    }
        
    def __init__(self, bitmask, pair):
        self.bitmask = bitmask
        self.pair = pair

    def tX_assigned(self) -> int:
        return (self.tX_values[self.pair] | 0b001)   # ORed with 0b0001 to set is_bitmask=1

    def update_bitmask(self, new_bitmask: int):
        self.bitmask = new_bitmask

    def encode_bitmask(self) -> int:
        # encodes metadata in first 4 bits -> ORed with delay info in lower bits
        bitmask_enc = (self.tX_assigned() << 20) | self.bitmask
        print(f"bm (bin): {bitmask_enc:024b}\t(hex): {hex(bitmask_enc)}")
        return bitmask_enc

    def convert2bytes(self):
        bitmask_enc = self.encode_bitmask()
        return bitmask_enc.to_bytes(3, byteorder='big')

    def write(self, serial_port: str, baud_rate: int):
        ser = serial.Serial(serial_port, baud_rate, timeout=1)
        bitmask_b = self.convert2bytes()
        ser.write(bitmask_b)
        ser.flush()