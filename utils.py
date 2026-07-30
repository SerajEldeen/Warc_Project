import os
import psutil
from charset_normalizer import from_bytes

def get_rss_memory_mb() -> float:
    """Gets the total Resident Set Size (RSS) memory of the current process in MB."""
    process = psutil.Process(os.getpid())
    return process.memory_info().rss / (1024 * 1024)

def decode_html_bytes(raw_bytes: bytes) -> str:
    """
    Fast decoding using UTF-8 first, then common Asian/European encodings,
    and falls back to charset-normalizer only as a last resort for performance.
    """
    for encoding in ("utf-8", "gb18030", "iso-8859-1"):
        try:
            return raw_bytes.decode(encoding)
        except UnicodeDecodeError:
            pass

    # Use heavy charset detection only if basic encodings fail
    try:
        result = from_bytes(raw_bytes).best()
        if result is not None:
            return str(result)
    except Exception:
        pass

    return raw_bytes.decode("utf-8", errors="replace")

def inspect_record_sample(parser_generator, extractor_fn=None, samples_to_show=2):
    """
    Pretty-prints parsed record metadata with focus on Chronological dates (WARC vs Published).
    """
    print("\n" + "="*65)
    print("      CHRONOLOGICAL DATA & RECORD METADATA SAMPLE")
    print("="*65)
    
    shown = 0
    for record in parser_generator:
        # Handle case when no extractor is provided
        if extractor_fn is None:
            print(f"URL            : {record['url']}")
            print(f"WARC Date      : {record['warc_date']} (Crawl Time)")
            print(f"Content-Type   : {record.get('content_type', 'text/html')}")
            print(f"HTML Size      : {len(record['raw_bytes']) / 1024:.1f} KB")
            print(f"RSS Memory     : {get_rss_memory_mb():.2f} MB")
            print("="*65 + "\n")
            break

        extracted = extractor_fn(record)
        words_count = extracted.get("word_count", len(extracted["clean_text"].split()))

        # Skip empty or redirect payloads (Filter by 20 WORDS)
        if words_count < 20:
            continue
            
        preview = " ".join(extracted["clean_text"].split())[:300]
        shown += 1
        
        print(f"Sample #{shown}")
        print(f"URL            : {record['url']}")
        print(f"WARC Date      : {record['warc_date']} (Crawl Time)")
        print(f"Published Date : {extracted.get('published_date', 'N/A')} (Content Time)")
        print(f"Content-Type   : {record.get('content_type', 'text/html')}")
        print(f"HTML Size      : {len(record['raw_bytes']) / 1024:.1f} KB")
        print(f"RSS Memory     : {get_rss_memory_mb():.2f} MB")
        print("-" * 65)
        print(f"Title          : {extracted.get('title', 'N/A')}")
        print(f"Links Count    : {extracted['links_count']}")
        print(f"Headings       : {extracted['headings_sample']}")
        print(f"Words          : {words_count}")
        print(f"Characters     : {extracted['text_length']}")
        print("-" * 65)
        print("TEXT PREVIEW:")
        print("-" * 65)
        print(preview + ("..." if len(preview) == 300 else ""))
        print("="*65 + "\n")
        
        if shown >= samples_to_show:
            break

if __name__ == "__main__":
    from parsers.parsers import parse_warc_fastwarc
    from extractors.extractors import extract_selectolax

    WARC_FILE = "data/raw_data_1gb.warc.gz"

    print("Inspecting Chronological Record Samples...")
    inspect_record_sample(parse_warc_fastwarc(WARC_FILE), extractor_fn=extract_selectolax, samples_to_show=2)