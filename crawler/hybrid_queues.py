import os
from collections import deque, defaultdict
import shutil
import re

class HybridQueueManager:
    def __init__(self, memory_limit=25, buffer_size=50, storage_dir='tmp/queues'):
        self.memory_limit = memory_limit
        self.buffer_size = buffer_size
        self.storage_dir = storage_dir
        if os.path.exists(self.storage_dir):
            shutil.rmtree(self.storage_dir)
        os.makedirs(self.storage_dir, exist_ok=True)

        self.queues = defaultdict(deque)
        self.write_buffers = defaultdict(list)
        self.disk_counts = defaultdict(int)

    def _get_file_path(self, domain):
        sanitized = re.sub(r'^https?://', '', domain)
        sanitized = re.sub(r'www\.', '', sanitized, count=1)
        sanitized = re.sub(r'[^\w.-]', '_', sanitized)
        hidden_filename = f".{sanitized}.queue"
        return os.path.join(self.storage_dir, hidden_filename)

    def _flush_buffer(self, domain):
        if domain in self.write_buffers:
            buffer = self.write_buffers.pop(domain)
            if buffer:
                file_path = self._get_file_path(domain)
                with open(file_path, 'a') as f:
                    for path in buffer:
                        f.write(path + '\n')

    def _load_from_disk(self, domain):
        file_path = self._get_file_path(domain)
        self._flush_buffer(domain)

        if not os.path.exists(file_path):
            self.disk_counts[domain] = 0
            return

        temp_file_path = file_path + ".tmp"
        remaining_lines_count = 0
        
        try:
            with open(file_path, 'r') as original_file, open(temp_file_path, 'w') as temp_file:
                for _ in range(self.memory_limit):
                    line = original_file.readline()
                    if not line:
                        break
                    stripped_line = line.strip()
                    if stripped_line:
                        self.queues[domain].append(stripped_line)
                
                for line in original_file:
                    temp_file.write(line)
                    remaining_lines_count += 1

            if remaining_lines_count > 0:
                os.replace(temp_file_path, file_path)
            else:
                os.remove(file_path)
            
            self.disk_counts[domain] = remaining_lines_count

        except FileNotFoundError:
            self.disk_counts[domain] = 0
        finally:
            if os.path.exists(temp_file_path):
                os.remove(temp_file_path)

    def append(self, domain, path):
        if len(self.queues[domain]) < self.memory_limit:
            self.queues[domain].append(path)
        else:
            self.write_buffers[domain].append(path)
            self.disk_counts[domain] += 1
            if len(self.write_buffers[domain]) >= self.buffer_size:
                self._flush_buffer(domain)

    def popleft(self, domain):
        if not self.queues[domain]:
            self._load_from_disk(domain)

        if not self.queues[domain]:
            return None
        
        return self.queues[domain].popleft()

    def get_queue_len(self, domain):
        return len(self.queues[domain]) + self.disk_counts[domain]

    def flush_all(self):
        for domain in list(self.write_buffers.keys()):
            self._flush_buffer(domain)

    def cleanup(self):
        if os.path.exists(self.storage_dir):
            shutil.rmtree(self.storage_dir)
