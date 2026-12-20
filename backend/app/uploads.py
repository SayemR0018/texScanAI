"""Parse the single multipart file in memory without a spooled temporary file."""

from io import BytesIO

from fastapi import HTTPException, Request
from PIL import Image
from python_multipart import MultipartParser
from python_multipart.exceptions import MultipartParseError
from python_multipart.multipart import parse_options_header


async def receive_image(request: Request, limit: int):
    mime, options = parse_options_header(request.headers.get("content-type", ""))
    boundary = options.get(b"boundary")
    if mime != b"multipart/form-data" or not boundary or len(boundary) > 200:
        raise HTTPException(422, "Supply a multipart image in the file field.")
    data = BytesIO()
    field = bytearray()
    value = bytearray()
    parts = 0
    found = complete = False
    oversized = HTTPException(413, "Image exceeds the upload limit.")

    def begin():
        nonlocal parts
        parts += 1
        if parts != 1:
            raise HTTPException(422, "Supply exactly one file.")

    def header():
        nonlocal found
        if field.lower() == b"content-disposition":
            _, params = parse_options_header(bytes(value))
            found = params.get(b"name") == b"file" and b"filename" in params
        field.clear()
        value.clear()

    def chunk(buf, start, end):
        if not found:
            raise HTTPException(422, "Missing file field.")
        if data.tell() + end - start > limit:
            raise oversized
        data.write(buf[start:end])

    def finish():
        nonlocal complete
        complete = True

    parser = MultipartParser(
        boundary,
        {
            "on_part_begin": begin,
            "on_header_field": lambda buf, a, b: field.extend(buf[a:b]),
            "on_header_value": lambda buf, a, b: value.extend(buf[a:b]),
            "on_header_end": header,
            "on_part_data": chunk,
            "on_end": finish,
        },
    )
    size = 0
    try:
        async for block in request.stream():
            size += len(block)
            if size > limit + 65536:
                raise oversized
            parser.write(block)
            if size - data.tell() > 65536:
                raise oversized
        parser.finalize()
    except MultipartParseError as exc:
        raise HTTPException(422, "Malformed multipart request.") from exc
    if not complete or not found:
        raise HTTPException(422, "Incomplete file upload.")
    if not data.tell():
        raise HTTPException(400, "Empty image.")
    data.seek(0)
    return data


def decode(data, max_pixels):
    header = data.read(12)
    if not (
        header.startswith((b"\xff\xd8", b"\x89PNG\r\n\x1a\n"))
        or (header[:4] == b"RIFF" and header[8:] == b"WEBP")
    ):
        raise HTTPException(415, "Choose a JPEG, PNG or WebP image.")
    try:
        with Image.open(data, formats=["JPEG", "PNG", "WEBP"]) as im:
            if im.width * im.height > max_pixels:
                raise HTTPException(413, "Image resolution is too large.")
            if getattr(im, "is_animated", False):
                raise HTTPException(415, "Use a still image.")
            im.load()
            return im.copy()
    except Image.DecompressionBombError as exc:
        raise HTTPException(413, "Image resolution is too large.") from exc
    except (OSError, ValueError, SyntaxError) as exc:
        raise HTTPException(400, "Image is damaged or incomplete.") from exc
