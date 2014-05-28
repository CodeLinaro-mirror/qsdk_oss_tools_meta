#!/bin/bash

for file in *.its; do
	mkimage -f ${file} ${file/.its/.img}
done
