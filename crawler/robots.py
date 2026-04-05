from protego import Protego
import crawler.config as config
from crawler.utils import get_session, join_url

def fetch_robots(domain):
    if domain in config.robots_cache:
        return
    try:
        session = get_session()
        r = session.get(domain + "/robots.txt", timeout=3)
        config.robots_cache[domain] = Protego.parse(r.text)
    except:
        config.robots_cache[domain] = Protego.parse("")

def can_fetch(domain, path):
    parser = config.robots_cache.get(domain)
    return True if not parser else parser.can_fetch(config.USER_AGENT, join_url(domain, path))

def get_crawl_delay(domain):
    parser = config.robots_cache.get(domain)
    if parser:
        delay = parser.crawl_delay(config.USER_AGENT)
        return delay if delay else config.DEFAULT_DELAY
    return config.DEFAULT_DELAY
