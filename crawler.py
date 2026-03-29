import threading
import time
import requests
from bs4 import BeautifulSoup
from urllib.parse import urlparse, urljoin
from collections import defaultdict, deque
from url_normalize import url_normalize
import argparse


lock = threading.Lock()

visited = set()
domain_queues = defaultdict(deque)
last_access = defaultdict(float)

total_visited = 0
stop_crawling = False

DELAY_PER_DOMAIN = 0




def split_url(url):
    parsed = urlparse(url)
    domain = parsed.netloc
    path = parsed.path or "/"

    if parsed.query:
        path += "?" + parsed.query

    return domain, path


def add_url(url):
    global stop_crawling

    url = url_normalize(url)
    domain, path = split_url(url)

    with lock:
        if not stop_crawling and url not in visited:
            domain_queues[domain].append(path)



def worker(max_pages):
    global total_visited, stop_crawling

    while True:
        if stop_crawling:
            return

        domain = None
        url = None

        with lock:
            for d, q in domain_queues.items():
                if q and time.time() - last_access[d] > DELAY_PER_DOMAIN:
                    domain = d
                    path = q.popleft()
                    url = f"https://{domain}{path}"
                    last_access[d] = time.time()
                    break

        if not url:
            time.sleep(0.1)
            continue

        with lock:
            if url in visited or stop_crawling:
                continue

            visited.add(url)
            total_visited += 1

            print(f"[{threading.current_thread().name}] ({total_visited}) {url}")

            if total_visited >= max_pages:
                stop_crawling = True
                print("\n🚫 Threshold atingido. Parando crawler...\n")
                return

        try:
            response = requests.get(url, timeout=5)

            soup = BeautifulSoup(response.text, "html.parser")

            for link in soup.find_all("a", href=True):
                absolute = urljoin(url, link["href"])
                add_url(absolute)

        except Exception as e:
            print(f"Erro em {url}: {e}")



def load_seeds(file_path):
    with open(file_path, "r") as f:
        for line in f:
            url = line.strip()
            if url:
                add_url(url)


def main():
    parser = argparse.ArgumentParser(description="Simple Multithreaded Web Crawler")
    parser.add_argument("-s", help="Arquivo com URLs iniciais")
    parser.add_argument("-t", type=int, default=4, help="Número de threads")
    parser.add_argument("-d", type=int, required=True, help="Máximo de páginas únicas a visitar")

    args = parser.parse_args()

    load_seeds(args.s)

    threads = []

    for i in range(args.t):
        t = threading.Thread(target=worker, args=(args.d,), daemon=True)
        t.start()
        threads.append(t)

    while not stop_crawling:
        time.sleep(0.5)

    for t in threads:
        t.join(timeout=1)

    print(f"\n✅ Total de páginas únicas visitadas: {total_visited}")


if __name__ == "__main__":
    main()
