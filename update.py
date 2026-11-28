#!/usr/bin/env python3
"""Türk kanal listesini indirir, yanıt vermeyenleri çıkarır, turk.m3u8 yazar."""
import sys
import urllib.error
import urllib.request
from concurrent.futures import ThreadPoolExecutor

SOURCE = "https://iptv-org.github.io/iptv/countries/tr.m3u"
OUTPUT = "turk.m3u8"
# Yalnızca bazı kanallar için isim parçaları yazın, örn. ["TRT", "Haber"]. Boş = hepsi.
ONLY = []
MIN_CHANNELS = 10  # Bundan az kanal çalışıyorsa eski listeye dokunma
TIMEOUT = 15


def parse(text):
    """Her kanalı (bilgi satırları, adres) olarak döndürür."""
    channels, info = [], []
    for line in text.splitlines():
        line = line.strip()
        if line.startswith("#EXTINF"):
            info = [line]
        elif line.startswith("#") and info:
            info.append(line)
        elif line and info:
            channels.append((info, line))
            info = []
    return channels


def headers(info):
    result = {"User-Agent": "Mozilla/5.0"}
    for line in info:
        if line.startswith("#EXTVLCOPT:http-user-agent="):
            result["User-Agent"] = line.split("=", 1)[1]
        elif line.startswith("#EXTVLCOPT:http-referrer="):
            result["Referer"] = line.split("=", 1)[1]
    return result


def works(channel):
    info, url = channel
    try:
        request = urllib.request.Request(url, headers=headers(info))
        with urllib.request.urlopen(request, timeout=TIMEOUT) as response:
            start = response.read(2048)
        if ".m3u8" in url:
            return b"#EXTM3U" in start
        return bool(start)
    except urllib.error.HTTPError as error:
        # GitHub sunucuları Türkiye dışında: bölge engelli kanalları silme
        return error.code in (403, 451)
    except Exception:
        return False


def main(source=SOURCE):
    request = urllib.request.Request(source, headers={"User-Agent": "Mozilla/5.0"})
    with urllib.request.urlopen(request, timeout=60) as response:
        channels = parse(response.read().decode("utf-8", "replace"))
    if ONLY:
        channels = [c for c in channels
                    if any(w.lower() in c[0][0].rsplit(",", 1)[-1].lower() for w in ONLY)]
    with ThreadPoolExecutor(max_workers=20) as pool:
        alive = [c for c, ok in zip(channels, pool.map(works, channels)) if ok]
    print(f"{len(alive)}/{len(channels)} kanal yanıt verdi")
    if len(alive) < MIN_CHANNELS:
        sys.exit("Çok az kanal: eski liste korundu")
    lines = ["#EXTM3U"]
    for info, url in alive:
        lines += info + [url]
    with open(OUTPUT, "w", encoding="utf-8") as file:
        file.write("\n".join(lines) + "\n")


if __name__ == "__main__":
    main(*sys.argv[1:])
