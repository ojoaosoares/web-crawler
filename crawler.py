import threading
import time
import requests
from bs4 import BeautifulSoup
from urllib.parse import urlparse, urljoin
from queue import PriorityQueue
from collections import defaultdict, deque
from protego import Protego

USER_AGENT = "SoaresCrawler/1.0"
DEFAULT_DELAY = 0.1

domain_queues = defaultdict(deque)
domain_pq = PriorityQueue()
in_queue = set()
visited = set()
scheduled = set()
last_access = {}
robots_cache = {}

total_visited = 0
stop_crawling = False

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


def fetch_robots(domain):
    if domain in robots_cache:
        return
    try:
        session = get_session()
        r = session.get(domain + "/robots.txt", timeout=3)
        robots_cache[domain] = Protego.parse(r.text)
    except:
        robots_cache[domain] = Protego.parse("")


def can_fetch(domain, path):
    parser = robots_cache.get(domain)
    if not parser:
        return True
    return parser.can_fetch(USER_AGENT, join_url(domain, path))


def get_crawl_delay(domain):
    parser = robots_cache.get(domain)
    if parser:
        delay = parser.crawl_delay(USER_AGENT)
        return delay if delay else DEFAULT_DELAY
    return DEFAULT_DELAY


def schedule_url(url):
    domain, path = split_url(url)
    full_url = join_url(domain, path)

    if stop_crawling or full_url in visited or full_url in scheduled:
        return

    domain_queues[domain].append(path)
    scheduled.add(full_url)

    if domain not in in_queue:
        next_time = last_access.get(domain, 0)
        domain_pq.put((next_time, domain))
        in_queue.add(domain)


def worker(max_pages):
    global total_visited, stop_crawling

    while not stop_crawling:
        try:
            next_time, domain = domain_pq.get(timeout=0.1)
        except:
            continue

        now = time.time()
        if now < next_time:
            time.sleep(next_time - now)

        if not domain_queues[domain]:
            in_queue.discard(domain)
            continue

        path = domain_queues[domain].popleft()
        url = join_url(domain, path)

        fetch_robots(domain)

        if not can_fetch(domain, path):
            in_queue.discard(domain)
            continue

        with threading.Lock():
            if url in visited or stop_crawling:
                in_queue.discard(domain)
                continue
            visited.add(url)
            total_visited += 1
            last_access[domain] = time.time()
            print(f"[{threading.current_thread().name}] ({total_visited}) {url}")

            if total_visited >= max_pages:
                stop_crawling = True
                return

        try:
            session = get_session()
            r = session.get(url, timeout=5)
            soup = BeautifulSoup(r.text, "html.parser")
            for link in soup.find_all("a", href=True):
                absolute = urljoin(url, link["href"])
                schedule_url(absolute)
        except Exception as e:
            print(f"Erro em {url}: {e}")

        if domain_queues[domain]:
            next_time = time.time() + get_crawl_delay(domain)
            domain_pq.put((next_time, domain))
        else:
            in_queue.discard(domain)


def load_seeds(file_path):
    with open(file_path, "r") as f:
        for line in f:
            url = line.strip()
            if url:
                schedule_url(url)


def main():
    import argparse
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
