"""将自然草色按非周期斑块混合；遮挡区和画外区也有独立的草甸笔触。"""
import cv2,numpy as np
def field(x,y):
    rng=np.random.default_rng(1378);n,m=x.shape
    def noise(side):
        coarse=rng.normal(0,1,(side,side)).astype('f')
        return cv2.resize(coarse,(m,n),interpolation=cv2.INTER_CUBIC)
    broad=noise(13)*7+noise(38)*3.5; close=noise(136)*3+noise(330)*2+rng.normal(0,1.35,x.shape)
    warm=noise(23)*3
    pix=np.stack([146+broad+close+warm,144+broad*.84+close*.88,87+broad*.65+close*.60-warm],axis=2)
    pix=np.uint8(np.clip(pix,0,255))
    for j in range(23000):
        u,v=rng.integers(1,m-4),rng.integers(2,n-4);d=int(rng.choice((-15,-7,8,16)))
        tone=tuple(int(t) for t in np.clip(pix[v,u].astype(int)+d,0,255))
        cv2.line(pix,(u,v),(u+int(rng.integers(-2,3)),v+int(rng.integers(1,4))),tone,1,cv2.LINE_AA)
    return pix