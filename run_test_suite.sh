#!/bin/bash

# Step 1: Run compare_threads.py to get performance results
echo "Running compare_threads.py..."
python3 tests/compare_threads.py

# Step 2: Run analize_throughput.py to find the best thread count
echo "Running analize_throughput.py..."
python3 tests/analize_throughput.py

# Step 3: Extract the best thread count from best_thread.txt
BEST_THREAD=$(grep "Best Thread Count" best_thread.txt | awk '{print $4}')
echo "Best thread count is: $BEST_THREAD"

# Step 4: Run main.py with the best thread count to collect 100,000 pages
echo "Running main.py with $BEST_THREAD threads to collect 100,000 pages..."
python3 main.py -s seeds-2023002138.txt -t $BEST_THREAD -n 100000 --stats > main_run_stats.txt

# Step 5: Run analize_corpus.py to analyze the collected data
echo "Running analize_corpus.py..."
python3 tests/analize_corpus.py

echo "Test suite finished."
