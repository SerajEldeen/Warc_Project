from typing import Generator, Dict, Any
from warcio.archiveiterator import ArchiveIterator as WarcioIterator
from fastwarc.warc import ArchiveIterator as FastWarcIterator, WarcRecordType # type: ignore

def parse_warc_fastwarc(file_path: str) -> Generator[Dict[str, Any], None, None]:
    """Yields raw byte payload and content-type from WARC records using FastWARC."""
    with open(file_path, 'rb') as stream:
        for record in FastWarcIterator(stream, record_types=WarcRecordType.response):
            if record.http_headers:
                content_type = record.http_headers.get('Content-Type', '')
                if 'text/html' in content_type:
                    yield {
                        "url": record.headers.get('WARC-Target-URI'),
                        "warc_date": record.headers.get('WARC-Date'),
                        "content_type": content_type,
                        "raw_bytes": record.reader.read()
                    }

def parse_warc_warcio(file_path: str) -> Generator[Dict[str, Any], None, None]:
    """Yields raw byte payload and content-type from WARC records using warcio."""
    with open(file_path, 'rb') as stream:
        for record in WarcioIterator(stream):
            if record.rec_type == 'response':
                content_type = record.http_headers.get_header('Content-Type', '') if record.http_headers else ''
                if 'text/html' in content_type:
                    yield {
                        "url": record.rec_headers.get_header('WARC-Target-URI'),
                        "warc_date": record.rec_headers.get_header('WARC-Date'),
                        "content_type": content_type,
                        "raw_bytes": record.content_stream().read()
                    }