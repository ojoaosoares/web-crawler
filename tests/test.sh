#!/bin/bash

SEEDS="seeds-2023002138.txt"
OUTPUT="results.txt"

echo "threads,time,pages,rate" > $OUTPUT

for t in $(seq 1 30)
do
    echo "Running with $t threads..."

    result=$(python ../main.py -s $SEEDS -n 100 -t $t --stats)

    time=$(echo "$result" | grep "Tempo total" | awk '{print $3}')
    pages=$(echo "$result" | grep "Páginas visitadas" | awk '{print $3}')
    rate=$(echo "$result" | grep "Taxa" | awk '{print $2}')

    echo "$t,$time,$pages,$rate" >> $OUTPUT
done

echo "Done! Results saved to $OUTPUT"