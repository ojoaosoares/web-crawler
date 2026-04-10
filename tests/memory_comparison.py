import subprocess
import psutil
import csv
import time
import os
from datetime import datetime
import numpy as np # For mean and std dev

# Configuration
SEEDS_FILE = "seeds-2023002138.txt"
MAX_PAGES = 100 # Changed from 1000 to 50000
NUM_THREADS = 1
PYTHON_EXECUTABLE = "python3" # Use system python as per user's request
NUM_RUNS = 30 # Number of times to run each scenario

# Test scenarios
scenarios = [
    {"name": "No Disk", "args": ["--no-disk"]},
    {"name": "No Hash", "args": ["--no-hash"]}, # Changed from "Hash" to "No Hash"
    {"name": "No Hash + No Disk", "args": ["--no-hash", "--no-disk"]}, # Changed from "Hash + No Disk"
    {"name": "Default", "args": []},
]

def run_crawler_and_monitor_memory(scenario_name, args):
    command = [
        PYTHON_EXECUTABLE,
        "main.py",
        "-s", SEEDS_FILE,
        "-n", str(MAX_PAGES),
        "-t", str(NUM_THREADS),
    ] + args


    print(command)

    process = subprocess.Popen(command, cwd=os.path.join(os.path.dirname(__file__), ".."))
    
    peak_memory_mb = 0
    
    try:
        p = psutil.Process(process.pid)
        while process.poll() is None: # While the process is still running
            try:
                # Get RSS (Resident Set Size) memory in bytes, convert to MB
                memory_info = p.memory_info()
                current_memory_mb = memory_info.rss / (1024 * 1024)
                if current_memory_mb > peak_memory_mb:
                    peak_memory_mb = current_memory_mb
            except (psutil.NoSuchProcess, psutil.AccessDenied):
                # Process might have just exited or access denied
                break
            time.sleep(0.1) # Check memory every 100ms
    except psutil.NoSuchProcess:
        print(f"Warning: Crawler process {process.pid} not found for monitoring.")
        
    process.wait() # Ensure the process has fully completed

    return peak_memory_mb

def main():
    all_results = []
    for scenario in scenarios:
        print(f"\n--- Running Scenario: {scenario['name']} ({NUM_RUNS} times) ---")
        memory_usages = []
        for i in range(NUM_RUNS):
            print(f"  Run {i+1}/{NUM_RUNS}...")
            peak_mem = run_crawler_and_monitor_memory(scenario["name"], scenario["args"])
            memory_usages.append(peak_mem)
            # Small delay between runs to ensure processes are cleaned up
            time.sleep(1) 
        
        avg_memory = np.mean(memory_usages)
        std_dev_memory = np.std(memory_usages)

        all_results.append({
            "Scenario": scenario["name"],
            "Args": " ".join(scenario["args"]),
            "Average Peak Memory (MB)": f"{avg_memory:.2f}",
            "Std Dev Peak Memory (MB)": f"{std_dev_memory:.2f}",
            "Max Pages": MAX_PAGES,
            "Threads": NUM_THREADS,
            "Runs": NUM_RUNS,
        })

    # Generate CSV report
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    csv_filename = f"memory_comparison_report_{timestamp}.csv"
    csv_path = os.path.join(os.path.dirname(__file__), csv_filename)

    if all_results:
        with open(csv_path, 'w', newline='') as csvfile:
            fieldnames = all_results[0].keys()
            writer = csv.DictWriter(csvfile, fieldnames=fieldnames)

            writer.writeheader()
            writer.writerows(all_results)
        print(f"\nMemory comparison report saved to {csv_path}")
    else:
        print("\nNo results to write to CSV.")

if __name__ == "__main__":
    main()
