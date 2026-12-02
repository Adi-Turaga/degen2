from Degen import Pulse, Bitmask

BAUD_RATE = 115200

p1 = {
    "t1": 0,
    "t2": 10e-6,
    "tX_sel": "tA",
    "F_clk": 50_000_000,
    "T_trig": 50e-6
}

b1 = {
    "pulse_sel": "tAB",
    "bitmask": 0b111
}

p2 = p1 | {"tX_sel": "tB"}

# ===================================
# RANDOM TESTING BELOW
# ===================================

p = Pulse(p1)
p.encode_delays()
#p.write('t1', 'COM5', BAUD_RATE)

p2 = Pulse(p2)
p2.encode_delays()

b = Bitmask(b1)
b.encode_bitmask()

p.write('t1', 'COM7', BAUD_RATE)
p2.write('t2', 'COM7', BAUD_RATE)
b.write('COM7', BAUD_RATE)

#b.write('COM5', BAUD_RATE)