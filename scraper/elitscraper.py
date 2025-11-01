import requests
from bs4 import BeautifulSoup

# Function to check case status on eLitigation
def check_case_status(case_name):
    url = "https://www.elitigation.sg/gd/Home/Index"
    params = {
        "filter": "SUPCT",
        "yearOfDecision": "All",
        "sortBy": "Score",
        "currentPage": 1,
        "sortAscending": "False",
        "searchPhrase": case_name,
        "verbose": "False",
    }

    # Headers to mimic a browser request
    headers = {
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
                      "AppleWebKit/537.36 (KHTML, like Gecko) "
                      "Chrome/117.0.0.0 Safari/537.36"
    }

    response = requests.get(url, params=params, headers=headers)
    if response.status_code != 200:
        return []
    
    # Try lxml first, fallback to html.parser if lxml is not available
    try:
        soup = BeautifulSoup(response.text, "lxml")
    except:
        soup = BeautifulSoup(response.text, "html.parser")

    # Parse results
    anchors = soup.find_all('a', class_='h5 gd-heardertext')
    results_list = []
    seen_urls = set()

    for a in anchors:
        title = a.text.strip()
        href = a.get('href', '') or ''
        full_url = href if href.startswith('http') else 'https://www.elitigation.sg' + href

        # Find the containing card body to extract extra metadata
        parent = a.find_parent(lambda t: t.name == 'div' and 'gd-card-body' in t.get('class', []))
        if not parent:
            parent = a.parent

        # Extract citation, decision date and case number if present
        citation = None
        decision_date = None
        case_number = None

        try:
            cit_el = parent.select_one('.citation-num-link .gd-addinfo-text')
            if cit_el:
                citation = cit_el.get_text(strip=True).rstrip('|').strip()

            date_el = parent.select_one('.decision-date-link .gd-addinfo-text')
            if date_el:
                # Remove label if present
                text = date_el.get_text(strip=True)
                # text might be like 'Decision Date: 8 Aug 2007 |'
                text = text.replace('Decision Date:', '').rstrip('|').strip()
                decision_date = text

            case_el = parent.select_one('.case-num-link .gd-addinfo-text')
            if case_el:
                case_number = case_el.get_text(strip=True).rstrip('|').strip()
        except Exception:
            # If parsing fails, continue with what we have
            pass

        # Deduplicate by URL
        if full_url in seen_urls:
            continue
        seen_urls.add(full_url)

        results_list.append({
            "title": title,
            "url": full_url,
            "citation": citation,
            "decision_date": decision_date,
            "case_number": case_number,
            "pdf": full_url.replace('/gd/s/', '/gd/gd/') + '/pdf' if '/gd/s/' in full_url else None,
        })

    return results_list


def fetch_case_content(url: str) -> str:
    """Fetch the case detail page and return cleaned text for in-app viewing/diffing.
    If the URL is external or blocked, may return an empty string.
    """
    base = "https://www.elitigation.sg"
    if url.startswith('/'):
        url = base + url

    headers = {
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
                      "AppleWebKit/537.36 (KHTML, like Gecko) "
                      "Chrome/117.0.0.0 Safari/537.36"
    }
    try:
        r = requests.get(url, headers=headers, timeout=10)
    except Exception:
        return ""
    if r.status_code != 200:
        return ""

    try:
        soup = BeautifulSoup(r.text, "lxml")
    except:
        soup = BeautifulSoup(r.text, "html.parser")