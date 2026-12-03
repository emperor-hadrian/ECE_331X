# By Hadrian Ward
# Meant to find a BLE signal and save a recording which can be used for later tests
# A burst lasts about 300us (https://rfessentials.com/resources/rf-glossary/ble-advertising/)

import sys
import adi
import numpy as np
import matplotlib.pyplot as plt
from math import *
from constants import *
import load_and_plot
import extract_bits
import digital_decode
import misc_analysis

SIGNAL_AVG_DB = 25# How much above noise floor to be considered the start of a signal
RX_HARDWARE_GAIN = 30# Increae of signal very weak and resolution is bad. Decrease if signal is clipping (about 35 dB)
SAVE_SAMPLE_MARGIN_BEFORE_AFTER = 300# Include noise before and after signal. Increase to be sure signal doesn't get cut off
DETECTION_WINDOW_SIZE_SAMPLES = 100# Average power for N samples must be above noise floor

def db(x):
	try:
		return 10*log(abs(x),10)
	except:# Math domain error when |x|=0
		return -100

# DOES NOT DECODE: That is for another function
# Returns: Either `None` if nothing found or a tuple (start, end) of indices where the signal starts and ends
def detect_ble(data):
	# Slide a "window" over data to see if frequency is less then 500KHz
	lowest_avg_db = None
	signal_start_i = None
	signal_end_i = None
	currently_in_signal = False
	for start_i in range(0,len(data),DETECTION_WINDOW_SIZE_SAMPLES):
		# Get mean
		data_subset = data[start_i::start_i+DETECTION_WINDOW_SIZE_SAMPLES]
		avg_db = db(np.mean(data_subset))
		# Check lowest to determine noise floor
		if lowest_avg_db == None or avg_db < lowest_avg_db:
			lowest_avg_db = avg_db
		assert(lowest_avg_db != None)
		# Find start
		if avg_db >= SIGNAL_AVG_DB and not currently_in_signal:
			signal_start_i = start_i
			currently_in_signal = True
		# Find end
		if avg_db < SIGNAL_AVG_DB and currently_in_signal:
			signal_end_i = start_i
			currently_in_signal = False
			break
	if signal_start_i == None:
		return None
	else:
		if signal_end_i == None:
			return (signal_start_i, len(data))
		else:
			return (signal_start_i, signal_end_i)

def init_sdr():
	sdr = adi.Pluto("ip:192.168.2.1")
	sdr.sample_rate = SAMPLE_RATE
	sdr.rx_rf_bandwidth = int(RX_RF_BANDWIDTH)
	sdr.rx_buffer_size = RX_BUFFER_SIZE
	sdr.gain_control_mode = "slow_attack"
	sdr.rx_hardwaregain = RX_HARDWARE_GAIN
	sdr.rx_lo = int(RX_LO)
	return sdr

def find_signals(try_decode=True, repeat=True, save=True, plot=True):
	sdr = init_sdr()
	print("SDR Setup")
	print("Looking for signals")
	first_time = True
	while repeat or first_time:
		first_time = False
		# Init these out of the loop so they remain in scope after loop ends
		data = None
		progress_code = None
		extra_info = None
		freq = None
		bin_offset = None
		samples_per_symbol = None
		bits = None
		while True:# Look for signals until find one
			data_untrimmed = sdr.rx()
			result = detect_ble(data_untrimmed)
			if result != None:
				start_index = max(0, result[0]-SAVE_SAMPLE_MARGIN_BEFORE_AFTER)
				end_index_exclusive = min(len(data_untrimmed), result[1]+SAVE_SAMPLE_MARGIN_BEFORE_AFTER)
				data = data_untrimmed[start_index:end_index_exclusive]
				if try_decode:
					freq = misc_analysis.instantaneous_frequency(data, SAMPLE_RATE)
					(bits, bin_offset, samples_per_symbol) = extract_bits.extract_binary(freq, SAMPLE_RATE)
					(progress_code, extra_info) = digital_decode.decode_ble_packet(bits, CHANNEL_INDEX)
					if progress_code >= 1:
						print(f"Progress code: {progress_code}")
						print(f"pdu_and_crc_bytes (String): {''.join([chr(n) for n in extra_info['pdu_and_crc_bytes']])}")
						break
				else:
					break
		print("Signal found")
		# Save
		if save:
			with open(get_file_path(), "w") as f:
				f.write("")
				for sample in data:
					f.write(f"{str(sample.real)},{str(sample.imag)}\n")
			print(f"Signal recording at {SAMPLE_RATE} S/s with {len(data)} samples saved to {get_file_path()}")
		# Plot
		if plot:
			print("If the signal looks good, go to the terminal and hit Ctrl-C to kill, closing the matplotlib windows will continue the program and probably overwrite the file.")
			load_and_plot.plot_mag_db(data)
			if try_decode:
				extract_bits.plot_freq_with_bits(freq, bits, bin_offset, samples_per_symbol)
			else:
				load_and_plot.plot_freq(freq)

def main():
	find_signals(try_decode=True, repeat=True, save=True, plot=True)

if __name__ == "__main__":
	main()