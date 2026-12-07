from os import getenv
import requests

def validate_ncbi_key(api_key: str) -> bool:
    if not api_key:
        return False
    try:
        # POST keeps the API key out of URLs and logs
        resp = requests.post(
            "https://eutils.ncbi.nlm.nih.gov/entrez/eutils/einfo.fcgi",
            data={"retmode": "json", "api_key": api_key},
            timeout=5,
        )
        if resp.status_code == 200 and "error" not in resp.json():
            return True
        if resp.status_code == 429:
            # Rate-limited means the key is valid, just currently busy
            return True
        return False
    except (requests.RequestException, ValueError):
        return False
