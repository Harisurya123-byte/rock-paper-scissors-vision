"""Synthetic 21-point hand landmarks for camera-free tests.

Extended fingers point up, away from the wrist. Folded fingers curl
their tip back down towards the palm, so the tip ends up closer to
the wrist than the PIP joint -- exactly what gestures.py measures.
"""


def make_hand(extended=()):
    extended = set(extended)
    lm = [(0.0, 0.0)] * 21
    lm[0] = (0.50, 0.90)  # wrist

    # Thumb: indices 1-4, sticks out to the left when extended.
    if "thumb" in extended:
        lm[1] = (0.42, 0.75)
        lm[2] = (0.34, 0.65)
        lm[3] = (0.27, 0.55)
        lm[4] = (0.19, 0.45)
    else:
        lm[1] = (0.42, 0.75)
        lm[2] = (0.38, 0.68)
        lm[3] = (0.42, 0.62)
        lm[4] = (0.47, 0.68)

    # Other fingers: (first index, base x)
    fingers = {"index": (5, 0.38), "middle": (9, 0.47),
               "ring": (13, 0.56), "pinky": (17, 0.65)}
    for name, (start, bx) in fingers.items():
        if name in extended:
            lm[start] = (bx, 0.65)      # mcp
            lm[start + 1] = (bx, 0.50)  # pip
            lm[start + 2] = (bx, 0.38)  # dip
            lm[start + 3] = (bx, 0.25)  # tip, far from wrist
        else:
            lm[start] = (bx, 0.65)
            lm[start + 1] = (bx, 0.52)
            lm[start + 2] = (bx, 0.60)
            lm[start + 3] = (bx, 0.70)  # tip curled back towards wrist
    return lm
