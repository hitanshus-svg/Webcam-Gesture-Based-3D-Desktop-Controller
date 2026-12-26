from math import dist

def classify(lm, w, h):
    p = [(l.x * w, l.y * h) for l in lm]

    fingers = [dist(p[0], p[t]) > dist(p[0], p[t-2]) for t in (8, 12, 16, 20)]

    if all(fingers):
        # (4 - 5) dot (5 - 17)
        thumb = ((p[4][0]-p[5][0])*(p[5][0]-p[17][0]) +
                 (p[4][1]-p[5][1])*(p[5][1]-p[17][1])) > 0
        return "Open_Palm" if thumb else "None"

    if fingers == [True, False, False, False]:
        return "Pointing_Up"
    if fingers == [True, True, False, False]:
        return "Victory"

    if not any(fingers):
        palm = dist(p[0], p[9])
        straight = dist(p[2], p[4]) > 0.9 * (dist(p[2], p[3]) + dist(p[3], p[4]))

        others = [p[i][1] for i in range(21) if i not in (3, 4)]
        margin = 0.3 * palm

        if straight and p[4][1] < min(others) - margin:
            return "Thumb_Up"
        if straight and p[4][1] > max(others) + margin:
            return "Thumb_Down"
        return "Closed_Fist"

    return "None"