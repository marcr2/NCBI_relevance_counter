from os import getenv
import requests
from dotenv import load_dotenv
load_dotenv(override=True)

def validate_ncbi_key(api_key: str) -> bool:
    if not api_key:
        print("Validation failed: NCBI_API_KEY is empty (not set in active environment).")
        return False

    print(f"Testing key {api_key[:4]}...{api_key[-4:]} (length={len(api_key)})")

    try:
        resp = requests.post(
            "https://eutils.ncbi.nlm.nih.gov/entrez/eutils/einfo.fcgi",
            data={"db": "pubmed", "retmode": "json", "api_key": api_key},
            timeout=15,
        )
        if resp.status_code == 200 and "error" not in resp.json():
            return True
        if resp.status_code == 429:
            return True
        print(f"NCBI rejected key (HTTP {resp.status_code}): {resp.text[:200]}")
        return False
    except (requests.RequestException, ValueError) as exc:
        print(f"Validation request failed ({type(exc).__name__}): {exc}")
        return False
