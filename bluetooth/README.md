# To search for and record signals

run `python3 live_record.py`, Configure what exactly it does by changing the arguments to the call to find_signals() in main()

When `repeat` and `save` are both True it will overwrite the file every time it finds another signal. If it plots a signal that looks good, go to the terminal and press ctrl-c to kill it. DO NOT CLOSE the matplotlib window because that will keep it running.

# Basic magnitude/frequency plot

run `python3 load_and_plot.py`

# Bit extracting

run `python3 extract_bits.py`

# To analyze frequency offset (for older module)

run `python3 part_a_b_c.py`

# Full digital decode attempt

run `python3 digital_decode.py`