"""Read the visible editor using local Tesseract 5."""
import csv
import io
import shutil
import subprocess
from pathlib import Path
from PIL import ImageOps


class OCR:
    def __init__(self, folder):
        self.check = lambda: None
        self.exe = shutil.which("tesseract") or r"C:\Program Files\Tesseract-OCR\tesseract.exe"

    def read(self, image, box, scale=2, padding=0):
        self.check()
        crop = ImageOps.invert(image.crop(box).convert("RGB"))
        crop = ImageOps.expand(crop, padding, fill="white")
        stream = io.BytesIO()
        crop.resize((crop.width * scale, crop.height * scale)).save(stream, "PNG")
        try:
            result = subprocess.run(
                [self.exe, "stdin", "stdout", "-l", "eng", "--psm", "6", "tsv"],
                input=stream.getvalue(), capture_output=True, check=True, timeout=15,
                creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
        except FileNotFoundError:
            raise RuntimeError("Install Tesseract 5 with English and add it to PATH.")
        self.check()
        lines = {}
        for row in csv.DictReader(result.stdout.decode().splitlines(), delimiter="\t", quoting=csv.QUOTE_NONE):
            if row["level"] != "5" or not row["text"]:
                continue
            group = row["block_num"], row["par_num"], row["line_num"]
            lines.setdefault(group, []).append(dict(
                text=row["text"], x=box[0]+int(row["left"])/scale-padding,
                y=box[1]+int(row["top"])/scale-padding,
                width=int(row["width"])/scale, height=int(row["height"])/scale))
        return [dict(text=" ".join(w["text"] for w in words), words=words)
                for words in lines.values()]

    def anchor(self, image, box, label):
        matches = [w for line in self.read(image, box, 3, 4) for w in line["words"]
                   if w["text"].upper() == label]
        if len(matches) != 1:
            raise RuntimeError(f"Can't locate {label}. Check layout and UI scale.")
        word = matches[0]
        return round(word["x"]), round(word["y"])

    def close(self):
        pass
