import threading
import time
import requests
from bs4 import BeautifulSoup
from urllib.parse import urlparse, urljoin
from queue import PriorityQueue, Queue, Empty
from collections import defaultdict, deque
from protego import Protego
from url_normalize import url_normalize
from warcio.warcwriter import WARCWriter
from warcio.statusandheaders import StatusAndHeaders
from io import BytesIO
import gzip
import json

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
stop_event = threading.Event()

visited_lock = threading.Lock()
scheduled_lock = threading.Lock()
queue_lock = threading.Lock()
inqueue_lock = threading.Lock()
last_access_lock = threading.Lock()
counter_lock = threading.Lock()

thread_local = threading.local()

warc_queue = Queue(maxsize=10000)
warc_file_index = 0
warc_page_count = 0
warc_writer = None
warc_stream = None

save_warc = True


def extract_debug_info(url, soup):
    title_tag = soup.find("title")
    title = title_tag.get_text(strip=True) if title_tag else ""

    for tag in soup(["script", "style", "noscript"]):
        tag.decompose()

    text = soup.get_text(separator=" ", strip=True)
    words = text.split()
    first_20 = " ".join(words[:20])

    data = {
        "URL": url,
        "Title": title,
        "Text": first_20,
        "Timestamp": int(time.time())
    }

    print(json.dumps(data, ensure_ascii=False))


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
    url = url_normalize(url)
    domain, path = split_url(url)
    full_url = join_url(domain, path)

    if stop_event.is_set():
        return

    with scheduled_lock:
        if full_url in scheduled:
            return
        scheduled.add(full_url)

    with visited_lock:
        if full_url in visited:
            return

    with queue_lock:
        domain_queues[domain].append(path)

    with inqueue_lock:
        if domain not in in_queue:
            with last_access_lock:
                next_time = last_access.get(domain, 0)
            domain_pq.put((next_time, domain))
            in_queue.add(domain)


def reschedule_domain(domain):
    with queue_lock:
        has_items = bool(domain_queues[domain])

    if has_items:
        next_time = time.time() + get_crawl_delay(domain)
        domain_pq.put((next_time, domain))
    else:
        with inqueue_lock:
            in_queue.discard(domain)


def worker(max_pages, debug_mode):
    global total_visited

    while not stop_event.is_set():
        try:
            next_time, domain = domain_pq.get(timeout=0.1)
        except Empty:
            continue

        if stop_event.is_set():
            break

        now = time.time()
        if now < next_time:
            time.sleep(next_time - now)

        with queue_lock:
            if not domain_queues[domain]:
                empty = True
            else:
                path = domain_queues[domain].popleft()
                empty = False

        if empty:
            with inqueue_lock:
                in_queue.discard(domain)
            continue

        url = join_url(domain, path)

        with scheduled_lock:
            scheduled.discard(url)

        skip = False
        with visited_lock:
            if url in visited:
                skip = True
            else:
                visited.add(url)

        if skip:
            reschedule_domain(domain)
            continue

        fetch_robots(domain)

        success = False

        try:
            if not can_fetch(domain, path):
                raise Exception()

            session = get_session()

            with last_access_lock:
                last_access[domain] = time.time()

            r = session.get(url, timeout=5)

            content_type = r.headers.get("Content-Type", "")
            if "text/html" not in content_type:
                raise Exception()

            if save_warc:
                warc_queue.put((url, r.content, r.status_code, dict(r.headers)))

            soup = BeautifulSoup(r.text, "html.parser")

            if debug_mode:
                extract_debug_info(url, soup)

            for link in soup.find_all("a", href=True):
                absolute = urljoin(url, link["href"])
                schedule_url(absolute)

            success = True

        except Exception:
            pass

        finally:
            if success:
                with counter_lock:
                    if total_visited >= max_pages:
                        stop_event.set()
                    else:
                        total_visited += 1
                        if total_visited >= max_pages:
                            stop_event.set()

            reschedule_domain(domain)


def open_new_warc():
    global warc_writer, warc_stream, warc_file_index, warc_page_count

    if warc_stream:
        warc_stream.close()

    filename = f"crawl_{warc_file_index}.warc.gz"
    warc_stream = gzip.open(filename, "wb")
    warc_writer = WARCWriter(warc_stream, gzip=False)

    warc_page_count = 0
    warc_file_index += 1


def warc_writer_thread():
    global warc_writer, warc_page_count

    while not stop_event.is_set() or not warc_queue.empty():
        try:
            url, content, status, headers = warc_queue.get(timeout=0.5)
        except Empty:
            continue

        if warc_writer is None or warc_page_count >= 1000:
            open_new_warc()

        record = warc_writer.create_warc_record(
            url,
            "response",
            payload=BytesIO(content),
            http_headers=StatusAndHeaders(
                f"HTTP/1.1 {status} {headers.get('Reason', '')}",
                list(headers.items()),
                protocol="HTTP/1.1"
            )
        )

        warc_writer.write_record(record)
        warc_page_count += 1

    if warc_stream:
        warc_stream.close()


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
    parser.add_argument("-n", "--max-pages", type=int, required=True)
    parser.add_argument("-d", "--debug", action="store_true")
    parser.add_argument("--stats", action="store_true")
    parser.add_argument("--no-warc", action="store_true")

    args = parser.parse_args()

    global save_warc
    save_warc = not args.no_warc

    start_time = time.time()

    load_seeds(args.seeds)

    if save_warc:
        wt = threading.Thread(target=warc_writer_thread, daemon=True)
        wt.start()
    else:
        wt = None

    threads = []
    for _ in range(args.threads):
        t = threading.Thread(
            target=worker,
            args=(args.max_pages, args.debug),
            daemon=True
        )
        t.start()
        threads.append(t)

    while not stop_event.is_set():
        time.sleep(0.2)

    for t in threads:
        t.join(timeout=1)

    if wt:
        wt.join()

    if args.stats:
        elapsed = time.time() - start_time
        print(f"Tempo total: {elapsed:.2f} segundos")
        print(f"Páginas visitadas: {total_visited}")
        if elapsed > 0:
            print(f"Taxa: {total_visited / elapsed:.2f} páginas/segundo")


if __name__ == "__main__":
    main()