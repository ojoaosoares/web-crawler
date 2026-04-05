import matplotlib.pyplot as plt
from matplotlib.ticker import MaxNLocator
import os

threads = []
times = []
throughputs = []

with open("results.txt", "r") as f:
    next(f)  # pular header
    for line in f:
        parts = line.strip().split(",")
        if len(parts) != 4:
            continue
        t, time, pps, _ = parts
        threads.append(int(t))
        times.append(float(time))
        throughputs.append(float(pps))

max_throughput = max(throughputs)
best_index = throughputs.index(max_throughput)
best_thread = threads[best_index]

with open("best_thread.txt", "w") as f:
    f.write(f"Best Thread Count: {best_thread}\n")
    f.write(f"Best Throughput: {max_throughput} pages/sec\n")

plt.figure(figsize=(10,5))

plt.plot(threads, throughputs, marker='o')

plt.xlabel("Número de Threads")
plt.ylabel("Throughput (páginas/s)")
plt.title("Throughput para coletar 100 páginas")

# ticks do eixo x
plt.xticks(threads[::2])  # a cada 2 threads

# mais “buckets” no eixo y
ax = plt.gca()
ax.yaxis.set_major_locator(MaxNLocator(nbins=20))  # aumenta para 20 divisões

plt.grid(True)

script_dir = os.path.dirname(os.path.abspath(__file__))
images_dir = os.path.join(script_dir, ".images")
os.makedirs(images_dir, exist_ok=True)
plt.savefig(os.path.join(images_dir, "throughput_performance.png"))
plt.show()
