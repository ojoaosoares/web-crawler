# SoaresCrawler

SoaresCrawler is a Python-based web crawler designed for performance and flexibility. It is built with a modular architecture and provides a test suite for performance analysis and corpus analysis.

## Features

- **Modular Architecture:** The crawler is organized into a package with clear separation of concerns, making it easy to extend and maintain.
- **Multithreaded:** The crawler uses multiple threads to fetch pages in parallel, maximizing throughput.
- **Politeness:** The crawler respects `robots.txt` rules and crawl delays.
- **WARC Storage:** The crawler stores the collected pages in WARC (Web ARChive) format.
- **Performance Analysis:** The test suite includes scripts to analyze the crawler's performance with different thread counts.
- **Corpus Analysis:** The test suite includes scripts to analyze the collected corpus, including domain distribution and word frequencies.

## Project Structure

```
.
├── crawler/                # The crawler package
│   ├── __init__.py
│   ├── config.py           # Global configurations
│   ├── hybrid_queues.py    # Hybrid memory/disk queue
│   ├── robots.py           # Robots.txt handling
│   ├── scheduler.py        # URL scheduling
│   ├── utils.py            # Utility functions
│   ├── warc_manager.py     # WARC file management
│   └── worker.py           # The crawling logic
├── tests/                  # Test-related scripts
│   ├── compare_threads.py  # Script to test different thread counts
│   ├── analize_throughput.py # Script to analyze the throughput results
│   └── analize_corpus.py   # Script to analyze the crawled content
├── main.py                 # The main entry point for the crawler
├── run_test_suite.sh       # The main script to run the entire test suite
├── seeds-2023002138.txt    # The seeds file
├── requirements.txt        # Python dependencies
├── corpus-link.txt         # Link to the collected corpus
└── .gitignore              # Git ignore file
```

## How to Run

### 1. Install Dependencies

```bash
pip install -r requirements.txt
```

### 2. Run the Crawler

To run the crawler directly, use the `main.py` script:

```bash
python3 main.py -s <seeds_file> -t <num_threads> -n <max_pages> [OPTIONS]
```

#### Command-line Options

- `-s, --seeds`: (Required) Path to the seeds file.
- `-t, --threads`: Number of worker threads to use (default: 10).
- `-n, --max-pages`: (Required) Maximum number of pages to crawl.
- `-d, --debug`: Enable debug mode.
- `--stats`: Display crawling statistics at the end.
- `--no-warc`: Disable writing pages to a WARC file.
- `--no-hash`: Deactivate hashing for `visited` and `scheduled` sets. By default, hashing is used. Disabling hashing will store the full URL, which can increase memory usage.
- `--memory-limit`: The maximum number of URLs to keep in memory for each domain's queue before offloading to disk. Defaults to 25. Higher values increase memory usage but can improve performance by reducing disk I/O.
- `--buffer-size`: The number of URLs to buffer in memory before writing them to the disk queue for a domain. Defaults to 50. Larger buffers can be more efficient but increase memory usage.
- `--no-disk`: A special mode where all queues are stored exclusively in memory, without using disk. This can be useful for performance testing in environments with ample RAM, but may lead to high memory consumption.

### 3. Run the Test Suite

To run the entire test suite, use the `run_test_suite.sh` script:

```bash
./run_test_suite.sh
```

To run the memory comparison tests and generate a CSV report, use the `memory_comparison.py` script:

```bash
python3 tests/memory_comparison.py
```

The `memory_comparison.py` script will execute the crawler with different configurations (e.g., with/without hashing, with/without disk queues) and monitor its peak memory usage, outputting the results to a CSV file.

The test suite will:

1.  Run the crawler with different thread counts to gather performance data.
2.  Analyze the performance data to find the optimal number of threads.
3.  Run the crawler with the optimal number of threads to collect 100,000 pages.
4.  Analyze the collected corpus and generate statistics.

## Collected Corpus

The corpus collected by the crawler is available for download at the following link:
[SoaresCrawler Corpus](https://drive.google.com/file/d/1CULs92FRfDMVtDuF044EipjEb_EyjTm_/view?usp=sharing)

## Dependencies

The project uses the following Python libraries:

- `beautifulsoup4`
- `certifi`
- `charset-normalizer`
- `idna`
- `Protego`
- `requests`
- `six`
- `soupsieve`
- `typing_extensions`
- `url-normalize`
- `urllib3`
- `warcio`
- `matplotlib`