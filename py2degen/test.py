from Degen import Degen

""" 
    format: ( n (NUM_WAVELENGTHS), ne (NUM_ELEMENTS), us (US_PULSES), pa (PA_PULSES) )

    [USER TIP] => to trigger just ONE wavelength:
        - Set n = 3 (NUM_WAVELENGTHS to 3)
        - Set the bitmask of the defined pulse to 3'b111 (trigger for all PA pulses)

"""

fpga = Degen(
    port="/dev/ttyUSB0",
    baud=115200,
    clk=50e6 # in MHz
)

""" programs 64 elements to trigger 3 wavelengths across 50 PA pulses; ignores 750 US pulses """
fpga.program(2, 64, 750, 50, recover_jtag=True) # recover_jtag will fix stale JTAG handles

fpga.set_pulse("AB", 0, 10e-6)          # programs a 10us pulse that triggers IMMIDIATELY after a PA trigger
fpga.set_pulse("CD", 500e-6, 510e-6)    # programs a 1-us pulse that triggers 0.5ms after a PA trigger

fpga.set_bitmask("AB", 0b001)           # configures AB pulse to be asserted first  
fpga.set_bitmask("CD", 0b010)           # confugures CD pulse to be asserted after AB

fpga.close()