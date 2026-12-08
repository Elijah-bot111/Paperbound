"""海盗屋两条支路的局部中线与可见半宽，单位为 UE 厘米。"""
import numpy as np

anchor = (-2200., 0.)
front = ((955,66,38), (848,88,44), (735,69,52), (620,22,56), (520,3,62), (460,3,75))
window = ((790,214,36), (520,260,38), (365,437,39), (235,485,41),
          (100,472,40), (-85,463,38), (-170,452,33), (-185,417,29))

# 铺木板处用同一条路继续导航，泥土贴花在台阶和木台外沿收住。
front_to_door = front + ((430,3,45), (380,3,43), (325,3,39), (268,3,34))
window_to_sill = window + ((-187,396,27), (-216,333,27), (-275,237,30),
                           (-285,150,30), (-220,87,26))

def path_distance(x, y, points):
    """返回到变宽折线路肩的有符号距离。每段在接头处以圆弧过渡。"""
    distance = np.full(np.broadcast_shapes(x.shape, y.shape), np.inf)
    for (ax, ay, ar), (bx, by, br) in zip(points, points[1:]):
        dx, dy = bx - ax, by - ay
        t = np.clip(((x - ax) * dx + (y - ay) * dy) / (dx*dx + dy*dy), 0., 1.)
        edge = np.hypot(x - ax - dx*t, y - ay - dy*t) - (ar + t*(br-ar))
        np.minimum(distance, edge, out=distance)
    return distance
