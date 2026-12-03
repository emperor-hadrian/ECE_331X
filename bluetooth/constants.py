import sys

SAMPLE_RATE = 8e6
RX_BUFFER_SIZE = 262144
RX_RF_BANDWIDTH = 2e6# No more then half sample rate because nyquist
RX_LO = 2.426e9
CHANNEL_INDEX = 38# Used for de-whitening
FILE_NAME = "recordings/ble_signal_save.csv"# Each line is: I,Q

def get_file_path():
    if len(sys.argv) > 1:
        return "recordings/" + sys.argv[1]
    else:
        return FILE_NAME