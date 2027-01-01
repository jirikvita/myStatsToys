#!/bin/bash

BASE_DIR="$(cd "$(dirname "$0")/.." && pwd)"
SIM_DIR="$BASE_DIR/simulated"
PY_DIR="$BASE_DIR/python"

for gen in EPOS ; do
#for gen in EPOS SIBYLL ; do
    # no Zprime:
    #for i in `ls | grep root_Inel | grep -v old | grep -v Zprime` ; do
    # Zprime
    #for i in `ls | grep root_Inel | grep -v old | grep Zprime` ; do
    # Em signal truncation test:
    #for i in `ls | grep root_Inel | grep -v old | grep EM` ; do
    #for i in `ls | grep root_Inel | grep EM1.125 | grep -v prim` ; do
    #for i in `ls | grep root_Inel | egrep "C_2|C_4|C_6" | grep -v prim` ; do

#        for i in `ls | grep root_Inel | grep Zprime_100.0` ; do
#        for i in `ls | grep root_Inel | grep Zprime_1000.0` ; do


#DEFAULT!
    for i in `ls "$SIM_DIR" | grep root_Inel | grep 999 | egrep  "Zprime|NoNewPhys" ` ; do

#    	for i in `ls | grep root_Inel | grep 999 | egrep  "Zprime" ` ; do
#	    for i in `ls | grep root_Inel | grep 999 | egrep  "NoNewPhys" ` ; do

	    
	#    for i in `ls | grep root_Inel | grep  Zprime | grep Gamma_1.0` ; do
# for i in `ls | grep root_Inel | grep  Zprime | grep Gamma_3` ; do

	#if [ -d nPiLogEi/$i ] ; then
	#  echo "*** nPiLogEi/$i ***"
  	#  ./cmpXmean.py nPiLogEi/$i $gen -b
      #fi
      if [ -d "$SIM_DIR/$i" ] ; then
	  echo "*** nPiLogEi/$i ***"
  	  python3 "$PY_DIR/cmpXmean.py" "$SIM_DIR/$i" "$gen" -b
      fi
  done
done
