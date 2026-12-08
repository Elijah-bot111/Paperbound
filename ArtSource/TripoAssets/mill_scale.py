"""不来梅岛布景尺寸。单位为厘米，给 Blender、导航烘焙和 UE 地图共用。"""
from math import cos,sin,radians

# 以石门槛和门房台阶作缩放中心，放大后仍留在旧小径终点。
mill_growth=1.18
gatehouse_growth=1.16
main_oak_growth=1.20
grove_growth=1.16

def anchored(origin, pivot, growth):
    return tuple(p+(v-p)*growth for v,p in zip(origin,pivot))

mill_shift=(1110.,-422.)
def east_site(x,y):
    return x+mill_shift[0],y+mill_shift[1]
mill_threshold=(*east_site(1160.-117.*1.10,266.+18.*1.10),178.)
mill_origin=anchored((*east_site(1160.,266.),178.),mill_threshold,mill_growth)
mill_unit=1.10*mill_growth
mill_axle=(-117.+(-99.7+117.)*1.34,18.+(22.5-18.)*1.52,223.+(268.25-100.)*.90)
# 作坊披檐比原叶片平面更靠前约 83 厘米，叶片会从披檐中间穿过。轮毂沿轴头方向（-X）外移，
# 让整片扫掠圆改从披檐前方通过。风轴保持与磨坊轴头同轴，只做平移，不倾斜。
sail_shift=110.
sail_lift=0.
sail_tilt=0.
sail_origin=(mill_origin[0]+mill_axle[0]*mill_unit-sail_shift,
             mill_origin[1]+mill_axle[1]*mill_unit,
             mill_origin[2]+mill_axle[2]*mill_unit+sail_lift)
sail_scale=(mill_unit,mill_unit*1.16,mill_unit*1.16)

angle=radians(-148.)
gatehouse_threshold=(94.+(.395*cos(angle)+.05*sin(angle))*328.,
                     480.+(.395*sin(angle)-.05*cos(angle))*328.,-2.)
gatehouse_origin=anchored((94.,480.,-2.),gatehouse_threshold,gatehouse_growth)
gatehouse_scale=tuple(s*gatehouse_growth for s in (3.28,3.28,3.3))
foundations=((mill_origin[0],mill_origin[1],164.*mill_growth,164.*mill_growth,0.),
             (gatehouse_origin[0],gatehouse_origin[1],168.*gatehouse_growth,152.*gatehouse_growth,-148.))
