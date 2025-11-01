import requests
from bs4 import BeautifulSoup

# Function to check statutes on SSO's Browse page (Their search page uses CloudFront to block scrapers)
def check_statute(statute_name: str) -> list:
    """
    Fetch the exact statute from Browse page.
    Returns a list containing a single dict: {"title": ..., "url": ...} when found.
    If not found or on error, returns an empty list.
    """
    base_url = "https://sso.agc.gov.sg/Browse/Act/Current/All/0"
    params = {
        "PageSize": "20",
        "SortBy": "Title",
        "SortOrder": "ASC",
        "ValidDate": "20251029",
        "TransactionDate": "20251029",
        "Title": statute_name
    }
    
    # Headers to mimic a browser request
    headers = {
        "User-Agent": (
            "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
            "AppleWebKit/537.36 (KHTML, like Gecko) "
            "Chrome/117.0.0.0 Safari/537.36"
        )
    }

    response = requests.get(base_url, params=params, headers=headers)
    if response.status_code != 200:
        return []

    # Try lxml first, fallback to html.parser if lxml is not available
    try:
        soup = BeautifulSoup(response.text, "lxml")
    except:
        soup = BeautifulSoup(response.text, "html.parser")
    table = soup.find("table", class_="browse-list")
    if not table:
        return []

    # Get all matching statutes (up to 20 as per PageSize parameter)
    results = []
    for link in table.select("a.non-ajax"):
        title = link.text.strip()
        # Use case-insensitive partial matching instead of exact match
        if statute_name.lower() in title.lower():
            href = "https://sso.agc.gov.sg" + link["href"]
            results.append({"title": title, "url": href})

    return results


def get_statute_versions(detail_url: str) -> list:
    """
    Given a statute detail URL (absolute or relative), fetch the page and
    return a list of all versions including current and historical.
    Returns a list of dicts: {"date": str, "url": full_url, "pdf": full_pdf_url_or_None, "status": str}
    """
    if detail_url.startswith('/'):
        base = "https://sso.agc.gov.sg"
        url = base + detail_url
    else:
        url = detail_url

    headers = {
        "User-Agent": (
            "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
            "AppleWebKit/537.36 (KHTML, like Gecko) "
            "Chrome/117.0.0.0 Safari/537.36"
        )
    }

    try:
        r = requests.get(url, headers=headers, timeout=10)
    except Exception:
        return []
    if r.status_code != 200:
        return []

    try:
        soup = BeautifulSoup(r.text, "lxml")
    except:
        soup = BeautifulSoup(r.text, "html.parser")

    versions = []
    base = "https://sso.agc.gov.sg"
    
    # Find all timeline entries including current version
    for li in soup.select("li"):  # Remove .mobile to catch all versions
        # Find the date link first
        timestamp_div = li.select_one("div.timestamp")
        if not timestamp_div:
            continue

        # Get all links in timestamp div
        links = timestamp_div.find_all('a')
        if not links:
            continue

        # Get main link and PDF link
        date_links = [a for a in links if not 'file-download' in a.get('class', [])]
        pdf_links = [a for a in links if 'file-download' in a.get('class', [])]
        
        if not date_links:
            continue
        
        date_link = date_links[0]
        href = date_link.get('href')
        if not href:
            continue
            
        date_text = date_link.get_text(strip=True)
        if not date_text or len(date_text) < 8:  # Basic date validation
            continue
            
        full_url = href if href.startswith('http') else base + href
        
        # Look for PDF link
        pdf_url = None
        if pdf_links:
            pdf_href = pdf_links[0].get('href')
            if pdf_href:
                pdf_url = pdf_href if pdf_href.startswith('http') else base + pdf_href

        # Check if this is the current version by looking for dot_selected
        is_current = bool(li.select_one(".dot_selected"))
            
        versions.append({
            "date": date_text,
            "url": full_url,
            "pdf": pdf_url,
            "status": "Latest Version" if is_current else "Historical Version",
            "is_current": is_current,
            # Convert date to sortable format (YYYY-MM-DD)
            "sort_date": _parse_date(date_text)
        })
    
    # Remove duplicates (keeping the first occurrence) and sort
    seen_dates = set()
    unique_versions = []
    for v in versions:
        if v["date"] not in seen_dates:
            seen_dates.add(v["date"])
            unique_versions.append(v)
    
    # Sort versions by date, latest first
    unique_versions.sort(key=lambda x: (not x["is_current"], -x["sort_date"]))
    return unique_versions

def _parse_date(date_str: str) -> int:
    """Convert date string to sortable integer (YYYYMMDD)"""
    try:
        # Split the date string
        parts = date_str.split()
        if len(parts) != 3:
            return 0
            
        day = int(parts[0])
        month_map = {
            'Jan': 1, 'Feb': 2, 'Mar': 3, 'Apr': 4, 'May': 5, 'Jun': 6,
            'Jul': 7, 'Aug': 8, 'Sep': 9, 'Oct': 10, 'Nov': 11, 'Dec': 12
        }
        month = month_map.get(parts[1], 0)
        year = int(parts[2])
        
        return year * 10000 + month * 100 + day
    except:
        return 0  # Return 0 for invalid dates so they sort to the end