import time
import json
from bs4 import BeautifulSoup
from urllib.parse import urljoin
from queue import Empty
import crawler.config as config
from crawler.utils import get_session, join_url, split_url
from crawler.robots import fetch_robots, can_fetch
from crawler.scheduler import schedule_url, reschedule_domain

def extract_debug_info(url, soup):
    title_tag = soup.find("title")
    title = title_tag.get_text(strip=True) if title_tag else ""
    for tag in soup(["script", "style", "noscript"]):
        tag.decompose()
    text = soup.get_text(separator=" ", strip=True)
    words = text.split()
    first_20 = " ".join(words[:20])
    print(json.dumps({"URL": url, "Title": title, "Text": first_20, "Timestamp": int(time.time())}, ensure_ascii=False))

def process_page(url, debug_mode):
    try:
        domain, path = split_url(url)
        fetch_robots(domain)
        if not can_fetch(domain, path):
            return False

        r = get_session().get(url, timeout=5)
        if "text/html" not in r.headers.get("Content-Type", ""):
            return False

        soup = BeautifulSoup(r.text, "html.parser")
        if debug_mode:
            extract_debug_info(url, soup)

        if config.save_warc:
            config.warc_queue.put((url, r.content, r.status_code, dict(r.headers), r.reason))

        for link in soup.find_all("a", href=True):
            absolute = urljoin(url, link["href"])
            target_domain, _ = split_url(absolute)
            with config.visited_lock:
                if hash(absolute) in config.visited:
                    continue
            with config.authority_locks[target_domain]:
                config.domain_authority[target_domain] += 1
            schedule_url(absolute)

        with config.visited_lock:
            config.visited.add(hash(url))
        with config.access_locks[domain], config.pages_locks[domain]:
            config.last_access[domain] = time.time()
            config.domain_pages[domain] += 1
        
        return True
    except Exception as e:
        # print(f"Error processing {url}: {e}")
        return False

def worker(max_pages, debug_mode):
    while not config.stop_event.is_set():
        try:
            next_time, _, domain = config.domain_pq.get(timeout=0.1)
        except Empty:
            continue

        now = time.time()
        if now < next_time:
            time.sleep(next_time - now)

        path = None
        with config.queue_locks[domain]:
            if config.domain_queues.get_queue_len(domain) == 0:
                with config.inqueue_lock:
                    config.in_queue.discard(domain)
                continue
            path = config.domain_queues.popleft(domain)

        if path is None:
            reschedule_domain(domain)
            continue
            
        url = join_url(domain, path)

        with config.scheduled_lock:
            config.scheduled.discard(hash(url))

        with config.visited_lock:
            if hash(url) in config.visited:
                reschedule_domain(domain)
                continue
        
        if process_page(url, debug_mode):
            with config.counter_lock:
                config.total_visited += 1
                if config.total_visited >= max_pages:
                    config.stop_event.set()

        reschedule_domain(domain)
