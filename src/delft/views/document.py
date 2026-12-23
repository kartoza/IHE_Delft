# -*- coding: utf-8 -*-
"""Document views."""
import os
import re

from django.http import HttpResponse, StreamingHttpResponse
from django_downloadview.response import DownloadResponse
from geonode.documents import views as document_views

RANGE_PATTERN = re.compile(r'^bytes=(\d*)-(\d*)$')


class FileRangeIterator:
    """Iterate over `length` bytes of a file, beginning at `start`."""

    chunk_size = 256 * 1024

    def __init__(self, file, start, length):
        self.file = file
        self.remaining = length
        self.file.seek(start)

    def __iter__(self):
        return self

    def __next__(self):
        data = self.file.read(min(self.chunk_size, self.remaining))
        if not data:
            raise StopIteration
        self.remaining -= len(data)
        return data

    def close(self):
        """Called by Django when the response is closed."""
        self.file.close()


def parse_range(header, size):
    """Return (start, end), both inclusive, of a Range header."""
    match = RANGE_PATTERN.match(header.strip())
    if not match or match.groups() == ('', ''):
        return None
    first, last = match.groups()
    if not first:
        # Suffix range, the last N bytes
        start, end = max(size - int(last), 0), size - 1
    else:
        start = int(first)
        end = min(int(last), size - 1) if last else size - 1
        if last and int(last) < start:
            return None
    if start >= size:
        raise ValueError('Range is not satisfiable')
    return start, end


def document_link(request, docid):
    """GeoNode document link with support of HTTP Range requests."""
    response = document_views.document_link(request, docid)
    if not isinstance(response, DownloadResponse):
        return response

    file = response.file
    size = file.seek(0, os.SEEK_END)
    start, end, status = 0, size - 1, 200

    if 'HTTP_IF_RANGE' not in request.META:
        try:
            byte_range = parse_range(request.META.get('HTTP_RANGE', ''), size)
        except ValueError:
            response.close()
            response = HttpResponse(status=416)
            response['Content-Range'] = f'bytes */{size}'
            return response
        if byte_range:
            start, end = byte_range
            status = 206

    length = end - start + 1
    ranged = StreamingHttpResponse(
        FileRangeIterator(file, start, length),
        status=status, content_type=response['Content-Type']
    )
    ranged['Accept-Ranges'] = 'bytes'
    ranged['Content-Length'] = str(length)
    if status == 206:
        ranged['Content-Range'] = f'bytes {start}-{end}/{size}'
    return ranged
