import requests
from urllib.parse import urlparse
import crawler.config as config

def get_session():
    if not hasattr(config.thread_local, "session"):
        s = requests.Session()
        s.headers.update({"User-Agent": config.USER_AGENT})
        config.thread_local.session = s
    return config.thread_local.session

def split_url(url):
    parsed = urlparse(url)
    domain = f"{parsed.scheme}://{parsed.netloc.lower().replace('www.', '')}"
    path = parsed.path or "/"
    if parsed.query:
        path += "?" + parsed.query
    return domain, path

def join_url(domain, path):
    return domain + path

def get_url_identity(url):
    if config.use_hash:
        return hash(url)
    return url
