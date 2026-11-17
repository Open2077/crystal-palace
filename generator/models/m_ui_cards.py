"""m_ui_cards (r21): the playing cards' faces for the table games' screen (resources/crystal_palace_games/web/cards):
the same art as the card models (m_cards.face / m_cards.back), 200 x 286 px WebP.

  python3 m_ui_cards.py <out dir>
"""
import os
import sys

from PIL import Image

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import m_cards  # noqa: E402

out = sys.argv[1]
os.makedirs(out, exist_ok=True)
n = 0
total = 0
for code, r, s in [(r + s, r, s) for s in m_cards.SUITS for r in m_cards.RANKS] + [("back", None, None)]:
    img = m_cards.back() if r is None else m_cards.face(r, s)
    name = "back" if r is None else code
    path = os.path.join(out, name + ".webp")
    img.convert("RGB").resize((200, 286), Image.LANCZOS).save(path, "WEBP", quality=86, method=6)
    total += os.path.getsize(path)
    n += 1
print("m_ui_cards: %d card faces, %d KB -> %s" % (n, total // 1024, out))
