#!/usr/bin/env python3
"""Fetch the sound files this copy leaves out, from their original repository. Run once: python3 get_sounds.py"""
import hashlib, sys, urllib.parse, urllib.request
from pathlib import Path
BASE = "https://raw.githubusercontent.com/Vincentwei1021/video-shotcraft/ab34074c46f78e9bce3ea8455203d5c684f136eb/"
FILES = {
    "assets/audio/bgm/bgm-tech-house.mp3": "ac7e28f0cdd6c607df199c759f34ca66cfebd881ea61c26473fb4cecebe64fa8",
    "assets/audio/bgm/cat-walk.mp3": "e241cba000ce12e52cadd4c9956274e391ef1f66d1e48a5dd40bfc21645aa489",
    "assets/audio/bgm/g-eazy-nba-type.mp3": "53f36075bca2aae5db288be815447fb36dc38227e45f248138bd1c75f1251830",
    "assets/audio/bgm/house-vibez.mp3": "eff4aceea32ed5f9651673cedfd86f5b2de143dd865f56d7b5c79d43dd9e81f5",
    "assets/audio/bgm/tonight-hiphop.mp3": "d5166b70a80bb4b42a6ff1713d3e36b2ab3bdf55edda89f573454e060ac7819e",
    "template/public/audio/click-camera.mp3": "042d01db7a4a0c492c580c0d3d64460c0ceb8638f0c6419d0e4b7a9ba2ac8eed",
    "template/public/audio/impact-cine.mp3": "9854bff8a78fcebef95350ff0ec72a41ba449ab372bbd601b55d84de13bd626d",
    "template/public/audio/keyboard.mp3": "152f78c3bff50cf018654a66e5de0260bdbad45d87af6051725fa479c517bdf9",
    "template/public/audio/pop.mp3": "14aad47518786ea2556b45f050fed2a301d521ff9dedd46b73701b3cc3d54a2e",
    "template/public/audio/riser-cine.mp3": "385340df21a87da878c23fa6ba1fdbe4059a4fd15d160bd45d20c9ecf7faecfc",
    "template/public/audio/sparkle.mp3": "c4ee1a64554bd413082173cd2045aacd5a65189a43c9d8f309530744e86098ad",
    "template/public/audio/swoosh-quick.mp3": "5d8153579cfbd4ec23738494dff8dec95b3737981578222b793eff9e3fdd4ca8",
    "template/public/audio/transition-snap.mp3": "9f7e4edb094569f9cb40e8dbb987a5fc20926b30326a1a9d827236960980f070",
    "template/public/audio/transition-soft.mp3": "0e25921648c66e30924892ee17110ae621243de770b2944496526845a15a9998",
    "template/public/audio/whoosh-big.mp3": "8af9843a636d3b4961f0c8b3545a21e674bd43d59f97d5c38d3f9a3f04674fd2",
    "template/public/audio/whoosh-fast.mp3": "b88fd5d484251930efd6eca78c4340339908ea29d1e69bd24fb5191a10da4f78"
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
