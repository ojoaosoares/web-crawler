from warcio.archiveiterator import ArchiveIterator
from urllib.parse import urlparse
from bs4 import BeautifulSoup
import matplotlib.pyplot as plt
import os
from collections import defaultdict
import re
import gzip

domain_pages = defaultdict(int)
tokens_per_page = []

def count_tokens(text):
    return len(re.findall(r"\w+", text))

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

print(f"Domínios únicos: {len(domain_pages)}")

pages_counts = list(domain_pages.values())
tokens_counts = tokens_per_page

plt.figure()
plt.hist(pages_counts, bins=50)
plt.xlabel("Páginas por domínio")
plt.ylabel("Frequência")
plt.title("Distribuição de páginas por domínio")
images_dir = os.path.join(script_dir, ".images")
os.makedirs(images_dir, exist_ok=True)
plt.savefig(os.path.join(images_dir, "pages_per_domain.png"))

plt.figure()
plt.hist(tokens_counts, bins=50)
plt.xlabel("Tokens por página")
plt.ylabel("Frequência")
plt.title("Distribuição de tokens por página")
plt.savefig(os.path.join(images_dir, "tokens_per_page.png"))