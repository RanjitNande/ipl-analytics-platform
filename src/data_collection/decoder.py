"""Decode one small JPEG or PNG in an isolated, resource-limited Ubuntu process."""

import io
import resource
import sys
import warnings

if __name__ == "__main__":
    resource.setrlimit(resource.RLIMIT_CPU, (4, 5))
    resource.setrlimit(resource.RLIMIT_AS, (192 * 1024**2,) * 2)
    resource.setrlimit(resource.RLIMIT_CORE, (0, 0))
    from PIL import Image, ImageOps

    warnings.simplefilter("error")
    Image.MAX_IMAGE_PIXELS = 2_000_000
    kind, width, height, *framing = sys.argv[1:]
    fingerprint = framing[-1:] == ["--dhash"]
    if fingerprint:
        framing.pop()
    raw = sys.stdin.buffer.read(2 * 1024**2 + 1)
    if (len(raw) > 2 * 1024**2 or kind not in ("JPEG", "PNG")
            or (kind == "JPEG" and not raw.endswith(b"\xff\xd9"))
            or (kind == "PNG" and not raw.endswith(b"IEND\xaeB\x60\x82"))):
        sys.exit(1)
    with Image.open(io.BytesIO(raw), formats=[kind]) as image:
        if image.size != (int(width), int(height)) or getattr(image, "n_frames", 1) != 1:
            sys.exit(1)
        image.verify()
    with Image.open(io.BytesIO(raw), formats=[kind]) as image:
        image.load()
        thumbnail = ImageOps.exif_transpose(image).convert("RGB")
        if fingerprint:
            if framing:
                sys.exit(1)
            # Compare adjacent brightness levels on the whole, upright image.
            pixels = thumbnail.convert("L").resize((9, 8), Image.Resampling.LANCZOS).tobytes()
            bits = 0
            for offset in range(0, 72, 9):
                for i in range(offset, offset + 8):
                    bits = (bits << 1) | (pixels[i] > pixels[i + 1])
            sys.stdout.buffer.write(bits.to_bytes(8, "big"))
            sys.exit(0)
        if framing:
            # Match the reviewed CSS frame. Crop only the display copy.
            zoom, position = map(int, framing)
            if not 100 <= zoom <= 200 or not 0 <= position <= 100:
                sys.exit(1)
            w, h = thumbnail.size
            unit = min(w / 3, h / 4) * 100 / zoom
            if unit < 200:
                sys.exit(1)
            left = (w - 3 * unit) / 2
            top = (h - 4 * unit) * position / 100
            thumbnail = thumbnail.resize((120, 160), Image.Resampling.LANCZOS,
                                         box=(left, top, left + 3 * unit, top + 4 * unit))
        else:
            thumbnail.thumbnail((160, 160), Image.Resampling.LANCZOS)
        thumbnail.info.clear()
        thumbnail.save(sys.stdout.buffer, "JPEG", quality=85)
