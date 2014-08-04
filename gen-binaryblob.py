#!/usr/bin/python

import struct
import sys
import os
import xml.etree.ElementTree as ET

class PartitionEntry:

	def __init__(self, pname, poff, plen, pattr):
		self.name = pname
		self.poff = poff
		self.plen = plen
		self.attr = pattr
		self.fn = ""

	def Format(self):
		return '%-16s 0x%08x 0x%08x 0x%08x' % (self.name, self.poff, self.plen, self.attr)

class PartitionTable:

	MaxPartEntries = 64

	def __init__(self, filename):
		self.filename = filename
		try:
			self.fp = open(filename, "rb")
			self.fp.seek(256)
		except IOError as e:
			print "I/O error({0}): {1}".format(e.errno, e.strerror)
			raise
		ptbl = struct.unpack('<IIII', self.fp.read(16))

		if not (ptbl[0] == 0x55ee73aa and ptbl[1] == 0xe35ebddb):
			print "Invalid system partition table file"
			self.fp.close
			exit(-1)

		self.pt = []

		for i in range(0, self.MaxPartEntries):
			name = str(self.fp.read(16))
			name = name[0 : name.index(chr(0))]
			#for j in range(0, 15):
				#print '[' + name[j] + ':' + str(ord(name[j])) + ']'
			fields = struct.unpack('<III', self.fp.read(12))
			off = fields[0] * blk_size
			if fields[1] == 0xffffffff:
				length = flash_size - off
			else:
				length = fields[1] * blk_size

			if len(name) == 0:
				break

			self.pt.append(PartitionEntry(name, off, length, fields[2]))


# (gdb) p sizeof(struct flash_partition_table)
# $1 = 0x1d0

#(gdb) ptype struct flash_partition_table
#type = struct flash_partition_table {
#    uint32 magic1;
#    uint32 magic2;
#    uint32 version;
#    uint32 numparts;
#    struct flash_partition_entry part_entry[16];
#}
#
#(gdb) ptype struct flash_partition_entry
#type = struct flash_partition_entry {
#    char name[16];
#    uint32 offset;
#    uint32 length;
#    uint8 attrib1;
#    uint8 attrib2;
#    uint8 attrib3;
#    uint8 which_flash;
#}

	def Print(self):
		for i in range(0, len(self.pt)):
			print '%2d: ' % i, self.pt[i].Format()

	def SetPartFile(self, namestr, filestr):
		for i in range(0, len(self.pt)):
			if (self.pt[i].name == namestr):
				self.pt[i].fn = filestr
				return 1
		return 0


	def Close(self):
		self.fp.close

part_table = None
blob = "blob.bin"
board_xml = "ap148-nor-ipq806x.xml"
verbose = 0
img_path = ""
pt_dump = 0
blk_size = 0
flash_size = 0

def CreateBlob():

	concat = " > "

	for i in range(0, len(part_table.pt)):

		if part_table.pt[i].fn == "":
			if verbose:
				print "Skipping " + part_table.pt[i].name
			continue

		cmd = "cat " + img_path + part_table.pt[i].fn + concat
		concat = " >> "
		cmd += blob

		pad = (part_table.pt[i].plen -
			os.stat(img_path + part_table.pt[i].fn).st_size)

		if pad > 0:
			cmd += " && dd if=/dev/zero count=1 bs=" + str(pad)
			cmd += " | tr \'\\000\' \'\\377\'" + concat + blob

		cmd = "(" + cmd + ")"

		if verbose:
			print cmd
		else:
			cmd += " 1>/dev/null 2>/dev/null"

		print ('%16s at 0x%08x <- %s' % (
			part_table.pt[i].name.ljust(16),
			part_table.pt[i].poff, part_table.pt[i].fn))

		if os.system(cmd) != 0:
			print "Command failed:\n" + cmd
			sys.exit(-1)

	print "Output file created: [" + blob + "]"

def XMLGetPartition(root, part_name):
	for entry in root:
		if entry.attrib.get('name') == part_name:
			return entry

        return None

def ParseBoardXML():
	global part_table
	global blk_size
	global flash_size

	mbn_list = [ 'SBL1', 'MIBIB', 'SBL2', 'SBL3', 'DDR', 'DDRCONFIG', 'SSD', 'TZ', 'RPM' ]

	try:
		tree = ET.parse(board_xml)
		root = tree.getroot()
	except :
		print "Error: Could not read [" + board_xml + "] or xml content is not proper"
		sys.exit(-1)

	blk_size = eval(root.get("sector_size").lower().replace('k', '*1024'))
	flash_size = eval(root.get("flash_size").lower().replace('m', '*1024*1024'))

	part_list = root.findall("partition")

	p = XMLGetPartition(part_list, 'MIBIB')

	part_table = PartitionTable(img_path + p.attrib.get('file'))

	if pt_dump != 0:
		part_table.Print()

	for i in range(0, len(mbn_list)):
		p = XMLGetPartition(part_list, mbn_list[i])
		if p != None:
			part_table.SetPartFile("0:" + mbn_list[i], p.attrib.get('file'))

def Usage(v):
	print sys.argv[0] + " [-i images directory] [-x board.xml [-d]] [-v] [-h] [-o blob]"
	print "	-d Dump partition table"
	print "	-h This message"
	print "	-i path where the mbn files are present"
	print "	-x Board description xml file"
	print "	-v verbose"
	print "	-o Output file name"
	sys.exit(v)

def main():
	global part_table
	global board_xml
	global verbose
	global img_path
	global blob
	global pt_dump

	i = 1
	while i < len(sys.argv):
		if (sys.argv[i] == '-i'):
			img_path = sys.argv[i + 1] + "/"
			i = i + 1
		elif (sys.argv[i] == '-o'):
			blob = sys.argv[i + 1]
			i = i + 1
		elif (sys.argv[i] == '-v'):
			verbose = 1
		elif (sys.argv[i] == '-x'):
			board_xml = sys.argv[i + 1]
			i = i + 1
		elif (sys.argv[i] == '-h'):
			Usage(0)	# doesn't return
		elif (sys.argv[i] == '-d'):
			pt_dump = 1
		else:
			Usage(-1)	# doesn't return

		i += 1

	ParseBoardXML()

	CreateBlob()


if __name__ == "__main__":
	main()

