# How to use

the current working directory (CWD) must be in the `bluetooth` folder for any of the programs to find the recording files. Use `cd bluetooth` to get there in the terminal.

All the programs can be run on their own.

## Specifying files

after the name of any of the programs, put the name of the file in the `recordings` folder. Example: `python3 extract_bits.py good_signal_iphone.csv`

The default is `ble_signal_save.csv`

# Live Recording

run `python3 live_record.py`, Configure what exactly it does by changing the arguments to the call to find_signals() in main()

When `repeat` and `save` are both True it will overwrite the file every time it finds another signal. If it plots a signal that looks good, go to the terminal and press ctrl-c to kill it. DO NOT CLOSE the matplotlib window because that will keep it running.

There are some constants at the start of `live_record.py` that can be changed if things aren't working well.

# Analysis

## Full digital decode attempt

run `python3 digital_decode.py`

## Basic magnitude/frequency plot

run `python3 load_and_plot.py`

## Bit extracting

run `python3 extract_bits.py`

## To analyze frequency offset (for older module)

run `python3 part_a_b_c.py`