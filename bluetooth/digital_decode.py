# After `extract_bits.py` in the pipeline
# Pretty good document: https://www.bluetooth.com/wp-content/uploads/2022/05/the-bluetooth-le-primer-v1.2.0.pdf

import load_and_plot
from constants import *
import extract_bits
import misc_analysis

ADVERT_PREAMBLE = 0b10101010
ADVERT_ACCESS_ADDRESS = 0x8E89BED6
# Copied from https://tyromancy.art/misc/sdr-mod2/
PDU_TYPES = {0: "ADV_IND", 1: "ADV_DIRECT_IND", 2: "ADV_NONCONN_IND", 3: "SCAN_REQ/AUX_SCAN_REQ",
	4: "SCAN_RSP", 5: "CONNECT_IND/AUX_CONNECT_REQ", 6: "ADV_SCAN_IND"}

# Little-endian
# Return: int
def bits_to_int(bits):
	sum = 0
	for (bit_i, bit) in enumerate(bits):
		if bit:
			sum += 1 << bit_i
	return sum

# Little-endian
# Return: int
def bytes_to_int(bytes_):
	sum = 0
	for (byte_i, byte_) in enumerate(bytes_):
		sum += (byte_ & 0xFF) << (byte_i * 8)
	return sum

# Implemented as a class to save the state when called multiple times
# https://github.com/tapeout/ble-baseband/blob/master/doc/whitening.md
# https://www.rfwireless-world.com/articles/bluetooth-physical-layer-header-data-payload-processing
class WhiteningFilter:
	def __init__(self, channel_i: int):
		self.n = 1 + sum([(((channel_i >> (5-n)) & 1) << (n+1)) for n in range(6)])
	def process_bits(self, bits):
		out = []
		for bit in bits:
			bit_intified = int(bit) & 1
			out.append((bit_intified ^ ((self.n >> 6) & 1)) == 1)
			self.shift()
		return out
	# Little-endian
	def shift(self):
		old_bit_6 = (self.n >> 6) & 1
		self.n = self.n << 1
		# Set LSB
		self.n += old_bit_6
		# Set bit 4 (XOR with old_bit_6)
		new_bit_4 = ((self.n >> 4) & 1) ^ old_bit_6
		self.n = (self.n & 0b1101111) | (new_bit_4 << 4)

# Both arguments are lists of booleans
# https://stackoverflow.com/questions/47839469/crc-bluetooth-low-energy-4-2
def generate_crc(payload_to_check, dividing_code):
	assert(dividing_code[-1])# MSB Must be 1
	payload_start_i = len(payload_to_check)-len(payload_to_check)-1
	current_remainder = payload_to_check[payload_start_i:]
	while payload_start_i > 0:
		new_remainder = [a ^ b for (a.b) in zip(current_remainder, dividing_code)]
		step_over_n = 0
		while (not new_remainder[-(1+step_over_n)]) and step_over_n <= len(new_remainder):
			step_over_n += 1
		# Check if all zeros
		if step_over_n > len(new_remainder):
			return new_remainder# TODO: Check if this is correct
		# TODO
	return current_remainder# TODO

class WhiteningFilter:
	def __init__(self, channel_i: int):
		self.n = 1 + sum([(((channel_i >> (5-n)) & 1) << (n+1)) for n in range(6)])
	def process_bits(self, bits):
		out = []
		for bit in bits:
			bit_intified = int(bit) & 1
			out.append((bit_intified ^ ((self.n >> 6) & 1)) == 1)
			self.shift()
		return out
	# Little-endian
	def shift(self):
		old_bit_6 = (self.n >> 6) & 1
		self.n = self.n << 1
		# Set LSB
		self.n += old_bit_6
		# Set bit 4 (XOR with old_bit_6)
		new_bit_4 = ((self.n >> 4) & 1) ^ old_bit_6
		self.n = (self.n & 0b1101111) | (new_bit_4 << 4)

# To test, see table 4.1 at https://www.bluetooth.com/wp-content/uploads/Files/Specification/HTML/Core-54/out/en/low-energy-controller/sample-data.html
def test_whitener(channel_i):
	w = WhiteningFilter(channel_i)
	bits = [int(b) for b in w.process_bits([False] * 64)]
	return " ".join(["".join([str(b) for b in bits[i*8:i*8+8]]) for i in range(8)])

# https://academy.nordicsemi.com/courses/bluetooth-low-energy-fundamentals/lessons/lesson-2-bluetooth-le-advertising/topic/advertisement-packet/
# Returns: (length in bits, success, type, data)
def decode_advertisement_data_structure(bytes_):
	parse_i = 0
	if 2 > len(bytes_):# Need room for length and type
		return (16, False, None, None)
	ad_length = bytes_[0]
	# TODO
	return (2, False, None, None)

def decode_advertisement_pdu_payload(bytes_, pdu_type: int):
	out = {}
	parse_i = 0
	if 6 > len(bytes_):
		return out
	out["bt_address"] = bytes_to_int(bytes_[0:6])
	parse_i = 6
	# AdvData
	if pdu_type == 1:# ADV_DIRECT_IND
		return out
	advertisement_data_structures = []# (type, data)
	while parse_i < len(bytes_):
		(length_bytes, success, ad_type, ad_data) = decode_advertisement_data_structure(bytes_[parse_i:])
		if not success:
			break
		advertisement_data_structures.append((ad_type, ad_data))
		parse_i += length_bytes
	out["advertisement_data_structures"] = advertisement_data_structures
	return out

# https://www.rfwireless-world.com/terminology/ble-advertising-data-packet-formats
# https://academy.nordicsemi.com/courses/bluetooth-low-energy-fundamentals/lessons/lesson-2-bluetooth-le-advertising/topic/advertisement-packet/
# This is only expecting advertising packets and won't work on anything else
# Returns: (Progress code, {"possible": other info})
#   Progress code:
#     0 - Did not find preamble + access address
#     1 - Found preamble + access address
#     2 - Enough bits for PDU Header
#     3 - Enough bits for PDU Payload
#     4 - Enough bits for CRC
def decode_ble_packet(bits, channel_i):
	progress_code = 0
	extra_info = {}
	# Step forward until next 5 bytes are equal to the preamble + access address
	parse_i = 0
	success = False
	while parse_i < len(bits) - 40:
		if bits_to_int(bits[parse_i:parse_i+8]) == ADVERT_PREAMBLE and bits_to_int(bits[parse_i+8:parse_i+40]) == ADVERT_ACCESS_ADDRESS:
			success = True
			break
		parse_i += 1
	if not success:
		return (progress_code, extra_info)
	extra_info["preamble_start_bit_i"] = parse_i
	parse_i += 40# Set to end of access address
	progress_code = 1
	# Now that start sequence has been found, convert everything now on to bytes to make things easier
	len_pdu_and_crc_bytes = (len(bits) - parse_i) // 8
	pdu_and_crc_bits = bits[parse_i:parse_i + (len_pdu_and_crc_bytes * 8)]# Make sure its length is a multiple of 8
	# Whitening is applied to the entire PDU + CRC, so de-whiten everything
	whitener = WhiteningFilter(channel_i)
	pdu_and_crc_bits_dewhitened = whitener.process_bits(pdu_and_crc_bits)
	pdu_and_crc_bytes = [bits_to_int(pdu_and_crc_bits_dewhitened[i*8:(i+1)*8]) for i in range(len_pdu_and_crc_bytes)]
	extra_info["pdu_and_crc_bytes"] = pdu_and_crc_bytes
	# Next is the BLE Advertising channel PDU (protocal data unit)
	# Header: 16 bits, Payload: Length in bytes is specified in header
	if 2 > len(pdu_and_crc_bytes):
		return (progress_code, extra_info)
	progress_code = 2
	pdu_header_bytes = pdu_and_crc_bytes[0:2]
	print(f"pdu_header_bytes: {' '.join([hex(n) for n in pdu_header_bytes])}")
	pdu_header_int = bytes_to_int(pdu_header_bytes)
	pdu_type = pdu_header_int & 0xF# 4 bits
	extra_info["pdu_type"] = pdu_type
	if pdu_type in PDU_TYPES:
		extra_info["pdu_type_str"] = PDU_TYPES[pdu_type]
	payload_len = pdu_header_int >> 8 & 0xFF
	extra_info["payload_len_bytes"] = payload_len
	#print(f"Payload len: {payload_len}")
	parse_i = 2
	# PDU Payload
	payload_end_i = parse_i+payload_len
	if payload_end_i > len(pdu_and_crc_bytes):
		return (progress_code, extra_info)
	progress_code = 3
	payload_bytes = pdu_and_crc_bytes[parse_i:payload_end_i]
	print(f"payload_bytes: {' '.join([hex(n) for n in payload_bytes])}")
	extra_info |= decode_advertisement_pdu_payload(payload_bytes, pdu_type)
	parse_i = payload_end_i
	# CRC (Checksum)
	crc_end_i = parse_i+3
	if crc_end_i > len(pdu_and_crc_bytes):
		return (progress_code, extra_info)
	progress_code = 4
	crc = bytes_to_int(pdu_and_crc_bytes[parse_i:crc_end_i])
	# TODO: Check CRC
	# Done
	return (progress_code, extra_info)

def main():
	data = load_and_plot.load_iq(get_file_path())
	freq = misc_analysis.instantaneous_frequency(data, SAMPLE_RATE)
	(bits, bin_offset, samples_per_symbol) = extract_bits.extract_binary(freq, SAMPLE_RATE)
	(progress_code, extra_info) = decode_ble_packet(bits, CHANNEL_INDEX)
	print(f"Progress code: {progress_code}")
	print(f"\nPacket decode result: {str(extra_info)}")
	if "pdu_and_crc_bytes" in extra_info:
		print(f"pdu_and_crc_bytes: {' '.join([hex(n) for n in extra_info['pdu_and_crc_bytes']])}")
		print(f"pdu_and_crc_bytes (String): {''.join([chr(n) for n in extra_info['pdu_and_crc_bytes']])}")

if __name__ == "__main__":
	main()