"""Build Surge and Mihomo AI lists from manually curated and upstream data."""
from datetime import datetime
from pathlib import Path
import ipaddress as ip
import json
import re
import subprocess

ROOT = Path(__file__).resolve().parents[1]
SOURCES = {
    "ink": "https://raw.githubusercontent.com/inkzuji/Rules/main/surge/AI.list",
    "domains": "https://ruleset.skk.moe/List/non_ip/ai.conf",
    "networks": "https://ruleset.skk.moe/List/ip/ai.conf",
    "voice": "https://openai.com/chatgpt-voice.json",
}
HEADER = """# Generated from Ai.manual.list by scripts/merge_ai.py
# Sources: https://github.com/inkzuji/Rules and https://openai.com/chatgpt-voice.json
# Includes modified Sukka rules (AGPL-3.0): https://github.com/SukkaW/Surge
# Source and changes: https://github.com/Z46I4W5476SJA/Rule
"""


def fetch(url):
    return subprocess.check_output([
        "curl", "--proto", "=https", "-fsSL", "--retry", "3",
        "--max-time", "40", "--max-filesize", "2097152", url
    ]).decode("utf-8-sig")


def parse(text):
    for line in text.splitlines():
        line = line.strip()
        if not line or line.startswith(("#", ";")):
            continue
        kind, sep, val = line.partition(",")
        if not sep or not val or len(line) > 1024 or any(ord(c) < 32 for c in line):
            raise ValueError("Malformed rule")
        kind, val = kind.upper(), val.strip()
        if kind in ("DOMAIN", "DOMAIN-SUFFIX", "DOMAIN-KEYWORD"):
            val = val.lower().rstrip(".")
            if not re.fullmatch(r"[a-z0-9_.-]+", val) or (kind != "DOMAIN-KEYWORD" and "." not in val):
                raise ValueError("Invalid domain")
        elif kind in ("IP-CIDR", "IP-CIDR6"):
            addr, _, opt = val.partition(",")
            net = ip.ip_network(addr)
            if (opt not in ("", "no-resolve") or net.version != (4 if kind == "IP-CIDR" else 6)
                    or not net.is_global or net.is_multicast or net.prefixlen < (8 if net.version == 4 else 16)):
                raise ValueError("Unexpected network")
            val = str(net) + (",no-resolve" if opt else "")
        elif kind == "IP-ASN":
            if not re.fullmatch(r"[1-9][0-9]{0,9}(,no-resolve)?", val):
                raise ValueError("Invalid ASN")
        elif kind == "PROCESS-NAME":
            if "," in val or "*" in val:
                raise ValueError("Unexpected process")
        elif kind == "URL-REGEX":
            if "," in val:
                raise ValueError("Unexpected regex")
            re.compile(val)
        else:
            raise ValueError("Unsupported rule type: " + kind[:30])
        yield kind + "," + val


def build(manual, sources, previous=""):
    voice = json.loads(sources["voice"])
    date = datetime.fromisoformat(voice["creationTime"].replace("Z", "+00:00")).date().isoformat()
    old = re.search(r"^# Voice: ([0-9-]+) (\d+)", previous, re.M)
    ips = {ip.IPv4Network(x["ipv4Prefix"]) for x in voice["prefixes"]}
    if any(x.prefixlen != 32 or not x.is_global or x.is_multicast for x in ips):
        raise ValueError("Invalid Voice address")
    if len(ips) < 400 or (old and (date < old[1] or len(ips) < int(old[2]) / 2)):
        raise ValueError("Stale or truncated Voice source")
    rules = list(parse(manual))
    for source, minimum in [("ink", 240), ("domains", 30), ("networks", 400)]:
        rows = list(dict.fromkeys(parse(sources[source])))
        if len(rows) < minimum:
            raise ValueError("Truncated source: " + source)
        # External ASN rules require a separate database and can match unrelated services.
        rules.extend(row for row in rows if not row.startswith("IP-ASN,"))
    rules.extend(f"IP-CIDR,{net},no-resolve" for net in sorted(ips))
    # Keep first occurrence and merge overlapping network ranges with identical options.
    unique = {}
    nets = {}
    for line in rules:
        kind, value = line.split(",", 1)
        if kind in ("IP-CIDR", "IP-CIDR6"):
            addr, _, opt = value.partition(",")
            nets.setdefault((kind, opt), set()).add(ip.ip_network(addr))
        else:
            unique[line] = None
    for (kind, opt), blocks in nets.items():
        for net in ip.collapse_addresses(blocks):
            unique[f"{kind},{net}" + ("," + opt if opt else "")] = None
    surge = list(unique)
    clash = [r for r in surge if not r.startswith("URL-REGEX,")]
    header = HEADER + f"# Voice: {date} {len(ips)}\n"
    print(f"Manual {len(list(parse(manual)))}, Voice {len(ips)}, Surge {len(surge)}, Mihomo {len(clash)}")
    return header + "\n".join(surge) + "\n", header + "payload:\n" + "".join(
        "  - " + json.dumps(line, ensure_ascii=False) + "\n" for line in clash)


if __name__ == "__main__":
    data = {k: fetch(url) for k, url in SOURCES.items()}
    outputs = build((ROOT / "Ai.manual.list").read_text(), data, (ROOT / "Ai.list").read_text())
    for name, content in zip(("Ai.list", "Ai.yaml"), outputs):
        (ROOT / name).write_text(content)
