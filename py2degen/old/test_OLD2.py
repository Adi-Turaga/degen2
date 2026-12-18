from Degen import Pulse, Bitmask

BAUD_RATE = 115200
F_CLK = 50e6
COM = "/dev/ttyUSB0" # Linux

pAB = Pulse(pair="AB", start_t=0, stop_t=10e-6, clk=50e6)
pCD = Pulse(pair="CD", start_t=0, stop_t=10e-6, clk=50e6)
bAB = Bitmask(bitmask=0b001, pair="AB")

pAB.print_encoding()
bAB.encode_bitmask()

pAB.write(COM, BAUD_RATE)
bAB.write(COM, BAUD_RATE)
