import threading
from collections import defaultdict, deque
from crawler.hybrid_queues import HybridQueueManager
from queue import PriorityQueue, Queue

USER_AGENT = "SoaresCrawler/1.0"
DEFAULT_DELAY = 0.1
MAX_WARC_PAGES = 1000

use_hash = False
memory_limit = 25
buffer_size = 50

domain_queues = HybridQueueManager(memory_limit=memory_limit, buffer_size=buffer_size)
domain_pages = defaultdict(int)
domain_authority = defaultdict(int)
last_access = {}
in_queue = set()
visited = set()
scheduled = set()
robots_cache = {}

queue_locks = defaultdict(threading.Lock)
pages_locks = defaultdict(threading.Lock)
authority_locks = defaultdict(threading.Lock)
access_locks = defaultdict(threading.Lock)
visited_lock = threading.Lock()
scheduled_lock = threading.Lock()
inqueue_lock = threading.Lock()
counter_lock = threading.Lock()

domain_pq = PriorityQueue()
total_visited = 0
stop_event = threading.Event()
thread_local = threading.local()

warc_queue = Queue(maxsize=10000)
warc_file_index = 0
warc_page_count = 0
warc_writer = None
warc_stream = None
save_warc = True
