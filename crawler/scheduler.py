import time
from url_normalize import url_normalize
import crawler.config as config
from crawler.utils import split_url, join_url, get_url_identity
from crawler.robots import get_crawl_delay

def compute_priority(domain):
    now = time.time()
    with config.access_locks[domain]:
        next_time = config.last_access.get(domain, now)
    with config.authority_locks[domain], config.pages_locks[domain]:
        score = -(config.domain_authority[domain] * 1.0 + config.domain_pages[domain] * 0.5)
    return (next_time + get_crawl_delay(domain), score, domain)

def schedule_domain(domain):
    config.domain_pq.put(compute_priority(domain))

def schedule_url(url):
    url = url_normalize(url)
    domain, path = split_url(url)
    full_url = join_url(domain, path)
    if config.stop_event.is_set():
        return
    
    identity = get_url_identity(full_url)
    with config.visited_lock:
        if identity in config.visited:
            return
    with config.scheduled_lock:
        if identity in config.scheduled:
            return
        config.scheduled.add(identity)

    with config.queue_locks[domain]:
        config.domain_queues.append(domain, path)
    with config.inqueue_lock:
        if domain not in config.in_queue:
            config.in_queue.add(domain)
            schedule_domain(domain)

def reschedule_domain(domain):
    with config.queue_locks[domain]:
        if config.domain_queues.get_queue_len(domain) == 0:
            with config.inqueue_lock:
                config.in_queue.discard(domain)
            return
    schedule_domain(domain)
