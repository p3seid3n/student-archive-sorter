"""Reviewable grouping, exact duplicate detection and offline OCR export."""
import hashlib
import io
import shutil
import subprocess
import tempfile
from pathlib import Path
from PIL import Image, ImageOps
from core import digest, safe_name, validate_roots

def duplicates(paths):
    seen = {}
    result = {}
    for path in paths:
        key = digest(path)
        if key in seen:
            result[path] = seen[key]
        else:
            seen[key] = path
    return result

def propose_groups(rows):
    """Conservative suggestion: same folder, explicit consecutive page numbers,
    same normalized title and kind, compatible dates. Never infer from topic alone."""
    groups = []
    for path, data in rows:
        previous = groups[-1][-1] if groups else None
        if previous:
            p, d = previous
            a, b = d.get("page_number"), data.get("page_number")
            if (p.parent == path.parent and not d.get("review") and not data.get("review")
                and type(a) is int and type(b) is int and a >= 1 and b == a + 1
                and d.get("title","").strip().casefold() == data.get("title","").strip().casefold()
                and data.get("title") and d.get("kind") == data.get("kind")
                and (not d.get("date") or not data.get("date") or d["date"] == data["date"])):
                groups[-1].append((path,data))
                continue
        groups.append([(path,data)])
    return groups

def searchable_pdf(paths, target, languages="deu+eng+fra"):
    """Tesseract produces image + invisible OCR text; pypdf combines pages."""
    from pypdf import PdfWriter
    exe = shutil.which("tesseract")
    if not exe:
        raise RuntimeError("Install Tesseract OCR and add it to PATH.")
    writer = PdfWriter()
    with tempfile.TemporaryDirectory() as tmp:
        tmp = Path(tmp)
        for i, path in enumerate(paths):
            image = tmp / f"{i}.png"
            base = tmp / f"{i}"
            with Image.open(path) as im:
                if getattr(im,"n_frames",1) != 1:
                    raise ValueError("Multipage TIFF must be split before export")
                ImageOps.exif_transpose(im).convert("RGB").save(image)
            subprocess.run([exe,str(image),str(base),"-l",languages,"pdf"],
                           check=True, capture_output=True, timeout=180)
            writer.append(str(base.with_suffix(".pdf")))
        buffer = io.BytesIO()
        writer.write(buffer)
        writer.close()
        payload = buffer.getvalue()
    # Exclusive creation, never overwrite; clean up partial writes.
    with target.open("xb") as out:
        try:
            out.write(payload)
        except BaseException:
            out.close()
            target.unlink()
            raise

def export_document(group, source, output, languages="deu+eng+fra"):
    source, output = validate_roots(source, output)
    first, metadata = group[0]
    for path, _ in group:
        if not path.resolve().is_relative_to(source) or path.parent != first.parent:
            raise ValueError("Group must contain pages in the same source folder")
    folder = output / "PDFs" / first.relative_to(source).parent
    if not folder.resolve().is_relative_to(output):
        raise ValueError("Unsafe output path")
    folder.mkdir(parents=True, exist_ok=True)
    identity = hashlib.sha256()
    for path, _ in group:
        identity.update(str(path.relative_to(source)).encode())
        identity.update(digest(path).encode())
    identity.update(languages.encode())
    suffix = identity.hexdigest()[:12]
    title = safe_name("_".join(filter(None,[metadata.get("date"), metadata.get("kind"), metadata.get("title")])) or first.stem)
    target = folder / f"{title}_{suffix}.pdf"
    if target.exists():
        raise FileExistsError(f"PDF already exists: {target}")
    searchable_pdf([p for p,_ in group], target, languages)
    return target
