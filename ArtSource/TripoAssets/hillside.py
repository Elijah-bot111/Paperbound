"""远坡的几何高度和植树高度共用同一个函数。单位为 UE 厘米。"""
from math import sin,cos,exp
def ridge_height(x,y):
    base=170+28*sin(y/320)+max(0,(abs(y)-680)/100)*10
    t=min(1,max(0,(x-1850)/540));t=t*t*(3-2*t)
    ripple=110+59*sin(y/570+x/840)+35*cos(y/201+x/340)
    rise=178*exp(-((x-2700-190*sin(y/730))/490)**2)+335*exp(-((x-4190-231*cos(y/810))/600)**2)
    h=base*(1-t)+(ripple+rise)*t
    if 1850<=x<2280 and abs(y)<1700:
        from mill_lane import ground,smooth
        v=smooth((x-1850)/430);return (ground(x,y)-3)*(1-v)+h*v
    return h
