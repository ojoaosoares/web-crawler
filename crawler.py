import threading
import time
import requests
from bs4 import BeautifulSoup
from urllib.parse import urlparse, urljoin
import heapq
import argparse
from collections import defaultdict, deque
from protego import Protego

frontier_lock = threading.Lock()
visited_lock = threading.Lock()

domain_queues = defaultdict(deque)
domain_heap = []
in_heap = set()

visited = set()
scheduled = set()

last_access = {}

robots_cache = {}
robots_locks = defaultdict(threading.Lock)

total_visited = 0
stop_crawling = False

DEFAULT_DELAY = 0.1
USER_AGENT = "SoaresCrawler/1.0"

thread_local = threading.local()


def get_session():
    if not hasattr(thread_local, "session"):
        s = requests.Session()
        s.headers.update({"User-Agent": USER_AGENT})
        thread_local.session = s
    return thread_local.session


def split_url(url):
    parsed = urlparse(url)
    domain = f"{parsed.scheme}://{parsed.netloc}"
    path = parsed.path or "/"
    if parsed.query:
        path += "?" + parsed.query
    return domain, path


def join_url(domain, path):
    return domain + path


def can_fetch(domain, path):
    if domain not in robots_cache:
        return True
    parser = robots_cache[domain]
    return parser.can_fetch(USER_AGENT, join_url(domain, path))


def get_crawl_delay(domain):
    if domain not in robots_cache:
        return DEFAULT_DELAY
    parser = robots_cache[domain]
    delay = parser.crawl_delay(USER_AGENT)
    return delay if delay is not None else DEFAULT_DELAY


def fetch_robots(domain):
    if domain in robots_cache:
        return

    with robots_locks[domain]:
        if domain in robots_cache:
            return
        try:
            session = get_session()
            response = session.get(domain + "/robots.txt", timeout=3)
            robots_cache[domain] = Protego.parse(response.text)
        except:
            robots_cache[domain] = Protego.parse("")


def schedule_url(url):
    global stop_crawling

    domain, path = split_url(url)
    full_url = join_url(domain, path)

    with frontier_lock:
        if stop_crawling or full_url in visited or full_url in scheduled:
            return

        domain_queues[domain].append(path)
        scheduled.add(full_url)

        if domain not in in_heap:
            next_time = last_access.get(domain, 0)
            heapq.heappush(domain_heap, (next_time, domain))
            in_heap.add(domain)


def worker(max_pages):
    global total_visited, stop_crawling

    while True:
        if stop_crawling:
            return

        with frontier_lock:
            if not domain_heap:
                domain = None
            else:
                next_time, domain = heapq.heappop(domain_heap)
                in_heap.discard(domain)

        if not domain:
            time.sleep(0.01)
            continue

        now = time.time()
        if now < next_time:
            time.sleep(next_time - now)

        with frontier_lock:
            if not domain_queues[domain]:
                continue
            path = domain_queues[domain].popleft()

        url = join_url(domain, path)

        if not can_fetch(domain, path):
            continue

        with visited_lock:
            if url in visited or stop_crawling:
                continue

            visited.add(url)
            total_visited += 1
            last_access[domain] = time.time()

            print(f"[{threading.current_thread().name}] ({total_visited}) {url}")

            if total_visited >= max_pages:
                stop_crawling = True
                print("\nThreshold atingido. Parando crawler.\n")
                return

        try:
            session = get_session()
            response = session.get(url, timeout=5)

            fetch_robots(domain)

            soup = BeautifulSoup(response.text, "html.parser")

            for link in soup.find_all("a", href=True):
                absolute = urljoin(url, link["href"])
                schedule_url(absolute)

        except Exception as e:
            print(f"Erro em {url}: {e}")

        delay = get_crawl_delay(domain)

        with frontier_lock:
            if domain_queues[domain]:
                next_time = time.time() + delay
                heapq.heappush(domain_heap, (next_time, domain))
                in_heap.add(domain)


def load_seeds(file_path):
    with open(file_path, "r") as f:
        for line in f:
            url = line.strip()
            if url:
                schedule_url(url)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("-s", "--seeds", required=True)
    parser.add_argument("-t", "--threads", type=int, default=10)
    parser.add_argument("-d", "--max-pages", type=int, required=True)

    args = parser.parse_args()

    load_seeds(args.seeds)

    threads = []

    for i in range(args.threads):
        t = threading.Thread(target=worker, args=(args.max_pages,), daemon=True)
        t.start()
        threads.append(t)

    while not stop_crawling:
        time.sleep(0.2)

    for t in threads:
        t.join(timeout=1)

    print(f"\nTotal de páginas únicas visitadas: {total_visited}")


if __name__ == "__main__":
    main()
