import csv
import time
import requests
from os import getenv
from pathlib import Path
from test_api_key import validate_ncbi_key

RAW_LINES = Path("gene_list.txt").read_text(encoding="utf-8") # import raw gene list
raw_key = (getenv("NCBI_API_KEY") or "").strip() # safely grab NCBI api key
ESEARCH_URL = "https://eutils.ncbi.nlm.nih.gov/entrez/eutils/esearch.fcgi"
results_dir = Path(__file__).resolve().parent.parent / "results"
results_dir.mkdir(parents=True, exist_ok=True) # make the results directory of it doesnt exist
OUTPUT_FILE = f"{results_dir}/breast_cancer_primary_audit.csv"

# strip of duplicates, as well as excess commas and whitespaces
genes = [g.strip() for g in RAW_LINES.replace("\n", ",").split(",") if g.strip()]
RAW_LINES = ",".join(genes)
unique_genes = sorted(set(genes))
print(f"Unique genes: {len(unique_genes)}")

# validate the NCBI key
if validate_ncbi_key(raw_key):
    NCBI_API_KEY = raw_key
    print("NCBI key valid! Fetching quickly (up to 10/sec)")
else:
    NCBI_API_KEY = None
    print("NCBI key unavailable or invalid, fetching slowly (up to 3/sec)...")

session = requests.Session()
results = []
for idx, gene in enumerate(unique_genes, 1):
    term = (
        f'("{gene}"[Title/Abstract] AND ("gene"[Title/Abstract] OR "protein"[Title/Abstract] '
        f'OR "expression"[Title/Abstract] OR "mutation"[Title/Abstract])) '
        f'AND "Breast Neoplasms"[MeSH Terms] '
        f'AND "Journal Article"[Publication Type] '
        f'NOT "Review"[Publication Type] '
        f'NOT "Systematic Review"[Publication Type] '
        f'NOT "Meta-Analysis"[Publication Type] '
        f'NOT "Preprint"[Publication Type]'
    )
    params = {
        "db": "pubmed",
        "term": term,
        "retmode": "json",
        "retmax": 5,
        "tool": "bc_gene_audit",
    }
    if NCBI_API_KEY:
        params["api_key"] = NCBI_API_KEY

    count, pmids = 0, ""
    for attempt in range(3):
        try:
            resp = session.get(ESEARCH_URL, params=params, timeout=15)
            if resp.status_code == 429:
                time.sleep(1.5 * (attempt + 1))
                continue
            resp.raise_for_status()
            esearch = resp.json().get("esearchresult", {})
            count = int(esearch.get("count", 0))
            pmids = ";".join(esearch.get("idlist", []))
            break
        except requests.RequestException as exc:
            if attempt == 2:
                print(f"Failed on {gene}: {exc}")
            time.sleep(1.0 * (attempt + 1))

    results.append((gene, count, pmids))

    if idx % 25 == 0 or idx == len(unique_genes):
        print(f"Processed {idx}/{len(unique_genes)}...")

    time.sleep(0.12 if NCBI_API_KEY else 0.36)

with open(OUTPUT_FILE, "w", newline="", encoding="utf-8") as f:
    writer = csv.writer(f)
    writer.writerow(["Gene", "Primary_NonReview_BC_Count", "Sample_PMIDs"])
    writer.writerows(results)
