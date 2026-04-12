import subprocess
import psutil
import csv
import time
import os
from datetime import datetime
import numpy as np # For mean and std dev

# Configuration
SEEDS_FILE = "seeds-2023002138.txt"
MAX_PAGES = 10000 # Changed from 1000 to 50000
NUM_THREADS = 27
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


    print(f"  [DEBUG] Running command: {' '.join(command)}")

    process = subprocess.Popen(command, cwd=os.path.join(os.path.dirname(__file__), ".."))
    print(f"  [DEBUG] Crawler process started with PID: {process.pid}")
    
    peak_memory_mb = 0
    
    try:
        p = psutil.Process(process.pid)
        print(f"  [DEBUG] Starting memory monitoring for PID: {process.pid}")
        monitoring_start_time = time.time()
        while process.poll() is None: # While the process is still running
            try:
                # Get RSS (Resident Set Size) memory in bytes, convert to MB
                memory_info = p.memory_info()
                current_memory_mb = memory_info.rss / (1024 * 1024)
                if current_memory_mb > peak_memory_mb:
                    peak_memory_mb = current_memory_mb
                
                # Debug print every 2 seconds
                if time.time() - monitoring_start_time > 2:
                    print(f"    [DEBUG] Still running... Current Memory: {current_memory_mb:.2f} MB, Peak: {peak_memory_mb:.2f} MB")
                    monitoring_start_time = time.time() # Reset timer

            except (psutil.NoSuchProcess, psutil.AccessDenied):
                # Process might have just exited or access denied
                print(f"  [DEBUG] psutil access error. Process {process.pid} may have ended.")
                break
            time.sleep(0.1) # Check memory every 100ms
        print(f"  [DEBUG] Memory monitoring loop finished for PID: {process.pid}.")
    except psutil.NoSuchProcess:
        print(f"  [WARNING] Crawler process {process.pid} not found for monitoring. It might have finished very quickly.")
        
    print(f"  [DEBUG] Waiting for process {process.pid} to terminate...")
    process.wait() # Ensure the process has fully completed
    print(f"  [DEBUG] Process {process.pid} terminated with exit code: {process.returncode}")

    return peak_memory_mb

def main():
    all_results = []
    print("--- Starting Memory Comparison Test Suite ---")
    for scenario in scenarios:
        print(f"\n--- Running Scenario: {scenario['name']} ({NUM_RUNS} times) ---")
        memory_usages = []
        for i in range(NUM_RUNS):
            print(f"  Run {i+1}/{NUM_RUNS} for scenario '{scenario['name']}'...")
            start_time = time.time()
            peak_mem = run_crawler_and_monitor_memory(scenario["name"], scenario["args"])
            end_time = time.time()
            print(f"  Run {i+1} finished in {end_time - start_time:.2f} seconds. Peak memory: {peak_mem:.2f} MB")
            memory_usages.append(peak_mem)
            # Small delay between runs to ensure processes are cleaned up
            time.sleep(1) 
        
        if not memory_usages:
            print(f"  [WARNING] No memory usage data collected for scenario: {scenario['name']}")
            continue

        avg_memory = np.mean(memory_usages)
        std_dev_memory = np.std(memory_usages)

        print(f"  --- Scenario '{scenario['name']}' Summary ---")
        print(f"  Average Peak Memory: {avg_memory:.2f} MB")
        print(f"  Std Dev Peak Memory: {std_dev_memory:.2f} MB")
        print(f"  --------------------------------------")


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
        print(f"\nGenerating CSV report at {csv_path}...")
        with open(csv_path, 'w', newline='') as csvfile:
            fieldnames = all_results[0].keys()
            writer = csv.DictWriter(csvfile, fieldnames=fieldnames)

            writer.writeheader()
            writer.writerows(all_results)
        print(f"--- Memory comparison report saved successfully ---")
    else:
        print("\n--- No results to write to CSV. Test suite finished with no data. ---")

if __name__ == "__main__":
    main()
