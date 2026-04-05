from io import BytesIO
import gzip
from queue import Empty
from warcio.warcwriter import WARCWriter
from warcio.statusandheaders import StatusAndHeaders
import crawler.config as config
import os

def open_new_warc():
    if config.warc_stream:
        config.warc_stream.close()
    
    warc_dir = "tests"
    os.makedirs(warc_dir, exist_ok=True)

    filename = os.path.join(warc_dir, f"crawl_{config.warc_file_index}.warc.gz")
    config.warc_stream = gzip.open(filename, "wb")
    config.warc_writer = WARCWriter(config.warc_stream, gzip=False)
    config.warc_page_count = 0
    config.warc_file_index += 1

def warc_writer_thread():
    while not config.stop_event.is_set() or not config.warc_queue.empty():
        try:
            url, content, status, headers, reason = config.warc_queue.get(timeout=0.5)
        except Empty:
            continue
        if config.warc_writer is None or config.warc_page_count >= config.MAX_WARC_PAGES:
            open_new_warc()
        
        sanitized_header_list = []
        for name, value in headers.items():
            str_name = str(name)
            str_value = str(value)
            
            sanitized_name = str_name.encode('ascii', 'replace').decode('ascii')
            sanitized_value = str_value.encode('ascii', 'replace').decode('ascii')
            
            sanitized_header_list.append((sanitized_name, sanitized_value))

        if isinstance(reason, str):
            sanitized_reason = reason.encode('ascii', 'replace').decode('ascii')
        else:
            sanitized_reason = str(reason).encode('ascii', 'replace').decode('ascii')

        status_line = f"HTTP/1.1 {status} {sanitized_reason}"

        record = config.warc_writer.create_warc_record(
            url, "response", payload=BytesIO(content),
            http_headers=StatusAndHeaders(status_line, sanitized_header_list, protocol="HTTP/1.1")
        )
        config.warc_writer.write_record(record)
        config.warc_page_count += 1
    if config.warc_stream:
        config.warc_stream.close()