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

p2 = p1 | {"tX_sel": "tB", "t2": 20e-6}
print(p2)

p1 = Pulse()