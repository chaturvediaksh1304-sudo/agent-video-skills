#!/usr/bin/env python3
"""Fetch the sound files this copy leaves out, from their original repository. Run once: python3 get_sounds.py"""
import hashlib, sys, urllib.parse, urllib.request
from pathlib import Path
BASE = "https://raw.githubusercontent.com/heygen-com/hyperframes/f9fe2b9a8c9678562765aa752e2aef1a30fdae91/skills/media-use/"
FILES = {
    "audio/assets/sfx/chime.mp3": "74823b1b27703c56e0652db838f503c150ce9c2442d47d27430af3d5121d6d12",
    "audio/assets/sfx/click-soft.mp3": "075e17bdac5c13662a1c9530050e0046f81d4138e00eb3bf30427a7b4404103d",
    "audio/assets/sfx/click.mp3": "075e17bdac5c13662a1c9530050e0046f81d4138e00eb3bf30427a7b4404103d",
    "audio/assets/sfx/error.mp3": "b4882e3941ca496b5038e7c7d64318419da9f69d3da9540a1c693adc639cf121",
    "audio/assets/sfx/glitch-1.mp3": "760b72bdaad71f83350e2ef3a9d037daf58f44855a05a6cce25d990f1ffb888a",
    "audio/assets/sfx/glitch-2.mp3": "b326efdf687f18f68f0df7443a65b0ea7a4a1287dfe3143ea23707cc645257f1",
    "audio/assets/sfx/glitch-3.mp3": "7ebe61cfd0d69a2d35d9ee3a88c26025101e999d5cc6bfb2df410f820b433042",
    "audio/assets/sfx/impact-bass-1.mp3": "634d5eda5eb7b501aca98393a64f3815eccf24157cd1d95df55aaec1b5000bd7",
    "audio/assets/sfx/impact-bass-2.mp3": "fb832995477784f44ba8533359d20caf706195b52117ecc2a33b3e63e3c1307b",
    "audio/assets/sfx/key-press.mp3": "bcc892df0898bf466162f14233c3e92a8c1ea351f6affd8a3a7e56c9a760bb72",
    "audio/assets/sfx/notification.mp3": "b1559967dedb7994a82371f10cec9f7f3992e6b147b4cd88d62112bcdc3f9ba3",
    "audio/assets/sfx/ping.mp3": "c54d088fa2709e6b3c9ce87594a9187d0d5338d3a8c683271f9c4353a8ee8c91",
    "audio/assets/sfx/pop.mp3": "19ab7193f626ff57fdeef60b45543bac416fcbcec803cfb417abe4b271c1b352",
    "audio/assets/sfx/riser.mp3": "d2f29d49f27dee7d3b25af22ffe5bebc39390cc5d5fb3b3e1c433499c77f3d1d",
    "audio/assets/sfx/sparkle.mp3": "a66b2829a307bcb5b1f6551d7cdc72fe45bbe9a91abfb994d28db8d5e4e42ea8",
    "audio/assets/sfx/typing.mp3": "944160652faeb7b32acc9341ede4d735a5c9a4ce3fe8509ef7eab91efb430487",
    "audio/assets/sfx/whoosh-cinematic.mp3": "0a0f3505856fdfa84ac6b86b3c55ccd0ef1eb4ff0907d7b6934002218a73404e",
    "audio/assets/sfx/whoosh-short.mp3": "c2efd9d902a59bf9ec5019035d7deadd17762136896b6e3cb6dd99ea50997a30",
    "audio/assets/sfx/whoosh.mp3": "c2efd9d902a59bf9ec5019035d7deadd17762136896b6e3cb6dd99ea50997a30"
}

def main(root=Path(__file__).resolve().parent):
    bad = 0
    for name, want in FILES.items():
        f = root / name
        if f.is_file() and hashlib.sha256(f.read_bytes()).hexdigest() == want: continue
        try:
            data = urllib.request.urlopen(BASE + urllib.parse.quote(name), timeout=60).read()
            if hashlib.sha256(data).hexdigest() != want: raise ValueError("the file has changed at its source")
            f.parent.mkdir(parents=True, exist_ok=True); f.write_bytes(data)
        except (OSError, ValueError) as e: bad += 1; print(f"  {name}: {e}")
    print(f"sounds: {len(FILES) - bad} of {len(FILES)} in place")
    return bad

if __name__ == "__main__": sys.exit(1 if main() else 0)
