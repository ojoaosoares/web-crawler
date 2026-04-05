import matplotlib.pyplot as plt
from matplotlib.ticker import MaxNLocator

threads = []
times = []

with open("results.txt", "r") as f:
    next(f)  # pular header
    for line in f:
        parts = line.strip().split(",")
        if len(parts) != 4:
            continue
        t, time, _, _ = parts
        threads.append(int(t))
        times.append(float(time))

min_time = min(times)
best_index = times.index(min_time)
best_thread = threads[best_index]

plt.figure(figsize=(10,5))

plt.plot(threads, times, marker='o')

plt.xlabel("Número de Threads")
plt.ylabel("Tempo (s)")
plt.title("Tempo para coletar 100 páginas")

# ticks do eixo x
plt.xticks(threads[::2])  # a cada 2 threads

# mais “buckets” no eixo y
ax = plt.gca()
ax.yaxis.set_major_locator(MaxNLocator(nbins=20))  # aumenta para 20 divisões

plt.grid(True)
plt.legend()
import os
script_dir = os.path.dirname(os.path.abspath(__file__))
images_dir = os.path.join(script_dir, ".images")
os.makedirs(images_dir, exist_ok=True)
plt.savefig(os.path.join(images_dir, "performance.png"))
plt.show()