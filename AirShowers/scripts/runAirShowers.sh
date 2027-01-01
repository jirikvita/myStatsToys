#!/bin/bash
# jk 6.9.2024, 16.7.2025

BASE_DIR="$(cd "$(dirname "$0")/.." && pwd)"
LOG_DIR="$BASE_DIR/logs"

batch=1

tunables=$*

mkdir -p "$LOG_DIR"

echo "Tunables:"
echo $tunables
tag=""
for tun in $tunables ; do
    tag=${tag}_${tun}
done

echo $tag

#for i in 11 11.5 12 12.5 13 13.5 14 14.5 15 15.5 16  ; do
for i in 12 12.5 13 13.5 14 14.5 15 15.5 16  ; do
#    for i in 16 ; do
#    for i in 16 15.5 ; do
#    for i in 16 ; do
#    for i in 15.5 16 ; do
    for j in `seq 0 50` ; do
	draw=0
	#if [ $j -gt 0 ] ; then
	#    draw=0
	#fi
	#if [ $i -gt 100000 ] ; then
	#    draw=0
	#fi
	echo "python3 $BASE_DIR/python/run_airsim.py $i $j $batch $draw $* >& $LOG_DIR/log_airsim_logE${i}_iter${j}${tag}.txt"


#	python3 $BASE_DIR/python/run_airsim.py $i $j $batch $draw $* >& $LOG_DIR/log_airsim_logE${i}_iter${j}${tag}.txt
    done
done


