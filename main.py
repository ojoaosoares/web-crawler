import argparse
import threading
import time
from crawler.scheduler import schedule_url
from crawler.warc_manager import warc_writer_thread
from crawler.worker import worker
import crawler.config as config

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
    parser.add_argument("-d", "--debug", action="store_true")
    parser.add_argument("-n", "--max-pages", type=int, required=True)
    parser.add_argument("--stats", action="store_true")
    parser.add_argument("--no-warc", action="store_true")
    parser.add_argument("--no-hash", action="store_true", help="Deactivate hashing for visited and scheduled sets. By default, hashing is used.")
    parser.add_argument("--memory-limit", type=int, help="In-memory queue size per domain.")
    parser.add_argument("--buffer-size", type=int, help="Size of the write buffer for disk queues.")
    parser.add_argument("--no-disk", action="store_true", help="Store all queues in memory, bypassing disk storage.")

    args = parser.parse_args()

    if args.no_hash:
        config.use_hash = False
    if args.memory_limit:
        config.memory_limit = args.memory_limit
    if args.buffer_size:
        config.buffer_size = args.buffer_size
    
    if args.no_disk:
        config.memory_limit = float('inf')
        config.buffer_size = float('inf')

    config.save_warc = not args.no_warc

    start_time = time.time()

    load_seeds(args.seeds)

    if config.save_warc:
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

    while not config.stop_event.is_set():
        time.sleep(0.2)

    for t in threads:
        t.join(timeout=1)

    if hasattr(config.domain_queues, 'flush_all'):
        print("Flushing queues to disk...", flush=True)
        config.domain_queues.flush_all()

    if wt:
        wt.join()

    if args.stats:
        elapsed = time.time() - start_time
        print(f"Tempo total: {elapsed:.2f} segundos")
        print(f"Páginas visitadas: {config.total_visited}")
        if elapsed > 0:
            print(f"Taxa: {config.total_visited / elapsed:.2f} páginas/segundo")

    if hasattr(config.domain_queues, 'cleanup'):
        print("Cleaning up temporary queue files...", flush=True)
        config.domain_queues.cleanup()


if __name__ == "__main__":
    main()
