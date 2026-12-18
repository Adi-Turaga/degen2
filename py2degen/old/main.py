from py2degen.Degen import Pulse, Bitmask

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
    "bitmask": 0b001
}

b2 = {
    "pulse_sel": "tCD",
    "bitmask": 0b010
}

p2 = p1 | {"tX_sel": "tB"}
p3 = p1 | {"tX_sel": "tC"}
p4 = p1 | {"tX_sel": "tD"}

p2_2 = p1 | {"tX_sel": "tB", "t1": 10e-6, "t2": 20e-6}

# ===================================
# RANDOM TESTING BELOW
# ===================================

p = Pulse(p1)
p2 = Pulse(p2)
p2_2 = Pulse(p2_2)

p.encode_delays()
p2.encode_delays()
p2_2.encode_delays()

"""
p3 = Pulse(p3)
p3.encode_delays()

p4 = Pulse(p4)
p4.encode_delays()

b = Bitmask(b1)
b2 = Bitmask(b2)

b.encode_bitmask()
b2.encode_bitmask()


p.write('t1', 'COM7', BAUD_RATE)
p2.write('t2', 'COM7', BAUD_RATE)
p3.write('t1', 'COM7', BAUD_RATE)
p4.write('t2', 'COM7', BAUD_RATE)

b.write('COM7', BAUD_RATE)
b2.write('COM7', BAUD_RATE)
"""

#b.write('COM5', BAUD_RATE)