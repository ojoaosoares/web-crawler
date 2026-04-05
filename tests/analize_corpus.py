from warcio.archiveiterator import ArchiveIterator
from urllib.parse import urlparse
from bs4 import BeautifulSoup
import matplotlib.pyplot as plt
import os
from collections import defaultdict, Counter
import re
import gzip

domain_pages = defaultdict(int)
tokens_per_page = []
all_words = []

def count_tokens(text):
    words = re.findall(r"\w+", text.lower())
    all_words.extend(words)
    return len(words)

def process_warc(file_path):
    with gzip.open(file_path, "rb") as stream:
        for record in ArchiveIterator(stream):
            if record.rec_type != "response":
                continue

            url = record.rec_headers.get_header("WARC-Target-URI")
            if not url:
                continue

            domain = urlparse(url).netloc
            domain_pages[domain] += 1

            try:
                content = record.content_stream().read()
                soup = BeautifulSoup(content, "html.parser")
                text = soup.get_text(" ", strip=True)
                tokens = count_tokens(text)
                tokens_per_page.append(tokens)
            except:
                continue

script_dir = os.path.dirname(os.path.abspath(__file__))
print(f"Looking for files in: {script_dir}")
for file in os.listdir(script_dir):
    if file.endswith(".warc.gz"):
        file_path = os.path.join(script_dir, file)
        print(f"Processando {file_path}")
        process_warc(file_path)

# --- Corpus Stats ---
unique_domains = len(domain_pages)
top_100_domains = sorted(domain_pages.items(), key=lambda item: item[1], reverse=True)[:100]
word_counts = Counter(all_words)
top_100_words = word_counts.most_common(100)

with open(os.path.join(script_dir, "corpus_stats.txt"), "w") as f:
    f.write(f"Unique domains: {unique_domains}\n\n")
    f.write("Top 100 most visited domains:\n")
    for domain, count in top_100_domains:
        f.write(f"{domain}: {count}\n")
    f.write("\nTop 100 most popular words:\n")
    for word, count in top_100_words:
        f.write(f"{word}: {count}\n")

print(f"Domínios únicos: {unique_domains}")

# --- Plots ---
pages_counts = list(domain_pages.values())
tokens_counts = tokens_per_page

images_dir = os.path.join(script_dir, ".images")
os.makedirs(images_dir, exist_ok=True)

plt.figure()
plt.hist(pages_counts, bins=50)
plt.xlabel("Páginas por domínio")
plt.ylabel("Frequência")
plt.title("Distribuição de páginas por domínio")
plt.savefig(os.path.join(images_dir, "pages_per_domain.png"))

plt.figure()
plt.hist(tokens_counts, bins=50)
plt.xlabel("Tokens por página")
plt.ylabel("Frequência")
plt.title("Distribuição de tokens por página")
plt.savefig(os.path.join(images_dir, "tokens_per_page.png"))
