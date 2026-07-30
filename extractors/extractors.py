import warnings
from typing import Dict, Any
from bs4 import BeautifulSoup, XMLParsedAsHTMLWarning
from selectolax.parser import HTMLParser
from utils import decode_html_bytes
import re
warnings.filterwarnings("ignore", category=XMLParsedAsHTMLWarning)

UNWANTED_TAGS = ["script", "style", "noscript", "header", "footer", "svg", "nav"]

def extract_publication_date(tree: HTMLParser) -> str:
    """
    Extracts publication date via Meta tags, <time> tag, or Text Fallback Regex.
    """
    # 1. Meta Tags Check
    meta_selectors = [
        ("meta[property='article:published_time']", "content"),
        ("meta[name='pubdate']", "content"),
        ("meta[name='publishdate']", "content"),
        ("meta[name='date']", "content"),
        ("meta[name='DC.date.issued']", "content"),
        ("meta[name='parsely-pub-date']", "content")
    ]
    
    for selector, attr in meta_selectors:
        node = tree.css_first(selector)
        if node and node.attributes.get(attr):
            date_val = node.attributes.get(attr).strip()
            if date_val:
                return date_val

    # 2. HTML5 <time> Tag Check
    time_node = tree.css_first("time")
    if time_node:
        datetime_val = time_node.attributes.get("datetime")
        if datetime_val:
            return datetime_val.strip()
        text_val = time_node.text(strip=True)
        if text_val:
            return text_val

    # 3. Fallback: Search for Date Patterns in HTML Text (e.g., 2016/2/20 or 2016-02-20)
    body_text = tree.body.text() if tree.body else tree.text()
    date_match = re.search(r'\b(19\d\d|20\d\d)[-/.](0?[1-9]|1[0-2])[-/.](0?[1-9]|[12]\d|3[01])\b', body_text)
    if date_match:
        return date_match.group(0)

    return "N/A"

def extract_selectolax(record: Dict[str, Any]) -> Dict[str, Any]:
    """
    Primary Production Extractor using Selectolax.
    """
    html_str = decode_html_bytes(record["raw_bytes"])
    tree = HTMLParser(html_str)
    
    # Extract Title FIRST
    title_node = tree.css_first("title")
    title = title_node.text(strip=True) if title_node else "N/A"
    
    # Extract Publication Date BEFORE removing tags
    pub_date = extract_publication_date(tree)
    
    # Decompose unwanted tags
    for tag in tree.css(", ".join(UNWANTED_TAGS)):
        tag.decompose()
        
    # Extract text & metadata from body
    body = tree.body
    text = body.text(deep=True, strip=True) if body else tree.text(deep=True, strip=True)
    headings = [node.text(strip=True) for node in tree.css("h1, h2, h3")]
    links_count = len(tree.css("a"))
    
    return {
        "title": title,
        "url": record["url"],
        "warc_date": record["warc_date"],
        "published_date": pub_date,  
        "clean_text": text,
        "text_length": len(text),
        "word_count": len(text.split()),
        "html_size_bytes": len(record["raw_bytes"]),
        "links_count": links_count,
        "headings_sample": headings[:3]
    }

def extract_bs4_lxml(record: Dict[str, Any]) -> Dict[str, Any]:
    """
    Legacy/Benchmark Extractor fallback.
    """
    html_str = decode_html_bytes(record["raw_bytes"])
    soup = BeautifulSoup(html_str, 'lxml')
    
    title = soup.title.get_text(strip=True) if soup.title else "N/A"
    
    for tag in soup(UNWANTED_TAGS):
        tag.decompose()
        
    body = soup.body
    text = body.get_text(separator=' ', strip=True) if body else soup.get_text(separator=' ', strip=True)
    headings = [h.get_text(strip=True) for h in soup.find_all(['h1', 'h2', 'h3'])]
    links_count = len(soup.find_all('a'))
    
    return {
        "title": title,
        "url": record["url"],
        "warc_date": record["warc_date"],
        "clean_text": text,
        "text_length": len(text),
        "word_count": len(text.split()),
        "html_size_bytes": len(record["raw_bytes"]),
        "links_count": links_count,
        "headings_sample": headings[:3]
    }