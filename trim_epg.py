import gzip
import os
import urllib.request
import xml.etree.ElementTree as ET

EPG_URLS = [
    "https://epgshare01.online/epgshare01/epg_ripper_IN1.xml.gz",
    "https://epgshare01.online/epgshare01/epg_ripper_US_SPORTS1.xml.gz",
    "https://epgshare01.online/epgshare01/epg_ripper_US2.xml.gz",
    "https://epgshare01.online/epgshare01/epg_ripper_UK1.xml.gz",
]

IDS_FILE = "epg_ids.txt"
OUT_FILE = "epg_trimmed.xml.gz"
TMP_FILE = "epg_trimmed.xml.gz.tmp"

with open(IDS_FILE, "r", encoding="utf-8") as f:
    wanted = {line.strip() for line in f if line.strip()}

seen, kept, ok_sources = set(), 0, 0
with gzip.open(TMP_FILE, "wb", compresslevel=9) as out:
    out.write(b'<?xml version="1.0" encoding="UTF-8"?>\n<tv>\n')
    for url in EPG_URLS:
        try:
            print(f"Fetching {url} ...")
            req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
            with urllib.request.urlopen(req, timeout=60) as resp:
                with gzip.GzipFile(fileobj=resp) as gz:
                    for _, elem in ET.iterparse(gz, events=("end",)):
                        if elem.tag == "channel":
                            cid = elem.attrib.get("id", "")
                            if cid in wanted and cid not in seen:
                                seen.add(cid)
                                out.write(ET.tostring(elem, encoding="utf-8") + b"\n")
                            elem.clear()
                        elif elem.tag == "programme":
                            if elem.attrib.get("channel", "") in wanted:
                                out.write(ET.tostring(elem, encoding="utf-8") + b"\n")
                                kept += 1
                            elem.clear()
            ok_sources += 1
        except Exception as ex:
            print(f"Warning: skipped {url} ({ex})")
    out.write(b"</tv>\n")

if ok_sources == 0 or kept == 0:
    os.remove(TMP_FILE)
    raise SystemExit("No EPG data downloaded; keeping previous file.")

os.replace(TMP_FILE, OUT_FILE)
print(f"Done: {len(seen)} channels, {kept} programmes, {os.path.getsize(OUT_FILE)/1024:.1f} KB")
