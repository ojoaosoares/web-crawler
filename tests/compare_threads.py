import subprocess
import time

def run_main(threads, max_pages):
    start_time = time.time()
    subprocess.run([
        "python3", "main.py",
        "-s", "seeds-2023002138.txt",
        "-t", str(threads),
        "-n", str(max_pages),
        "--no-warc"
    ])
    end_time = time.time()
    return end_time - start_time

def main():
    results = []
    max_pages = 100
    thread_counts = range(1, 21)

    with open("results.txt", "w") as f:
        f.write("threads,time,pages_per_second,total_pages\n")

    for threads in thread_counts:
        print(f"Running with {threads} threads...")
        elapsed_time = run_main(threads, max_pages)
        pages_per_second = max_pages / elapsed_time if elapsed_time > 0 else 0
        
        with open("results.txt", "a") as f:
            f.write(f"{threads},{elapsed_time},{pages_per_per_second},{max_pages}\n")
        
        print(f"Time: {elapsed_time:.2f}s, Pages/sec: {pages_per_second:.2f}")

if __name__ == "__main__":
    main()
