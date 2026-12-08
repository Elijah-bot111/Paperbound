"""溪流材质，近岸透底，视线贴近水面时反射增加。所有距离以厘米计。"""
import unreal as u
from mill_stream_settings import wake_stones

# 波面法线：顺流方向的细纹加两层交叉波。
NORMAL = """
    float bx=(P.x-170.)/420.;float bend=saturate(1.-bx*bx);
    float across=P.y+555.-.055*P.x-31.*sin(P.x/210.)+200.*bend*bend+1060.*smoothstep(1000.,2100.,P.x);
    float wx=P.x+TimeSec*22.+4.2*sin(across*.041+TimeSec*.65); float wy=across;
    float wa=wx*.106+wy*.038+.93*sin(wy*.072+wx*.017);
    float wb=wx*.041-wy*.095+.65*sin(.043*wx-.024*wy);
    float wc=wx*.21+wy*.17+sin(wy*.072-wx*.061);
    float fine=1.-smoothstep(.38,1.4,fwidth(wc));
    float wg=sin(wa)*.073+sin(wb)*.052+sin(wc)*.022*fine;
    float wh=sin(wa)*.037-sin(wb)*.068+sin(wc)*.024*fine;
    float3 nrm=normalize(float3(-wg*1.5-.019,-wh*1.5,1.));
"""

# 两岸距离、石心尾迹、顺流浪花带和波峰闪光，透明度与颜色共用。
SHARED = """
    float cy=-555.+.055*P.x+31.*sin(P.x/210.)-200.*bend*bend-1060.*smoothstep(1000.,2100.,P.x);
    float y=P.y-cy;float w=153.+16.*sin(P.x/189.)+8.*sin(P.x/81.);
    float shallow=smoothstep(.52,.98,abs(y)/w);
    float3 dir=normalize(V);
    float grazing=.04+.34*pow(1.-saturate(dot(nrm,dir)),3.);
    float bxShadow=(P.x-610.)/53.;float bridge=1.-.48*exp(-bxShadow*bxShadow);
    float3 rocks[5]={STONES};float foam=0.;
    [unroll] for(int i=0;i<5;i++){
        float back=rocks[i].x-P.x;float offset=abs(y-rocks[i].y);
        float wakeDistance=offset-rocks[i].z*.86-back*.17;
        float wake=smoothstep(-2.,5.,back)*(1.-smoothstep(7.,66.,back))*exp(-wakeDistance*wakeDistance*.095);
        foam+=wake*smoothstep(-.2,.88,sin(back*.23-TimeSec*4.+sin(y*.3)));
    }
    float streakPhase=y*.21+2.4*sin(P.x*.012+TimeSec*.21)+.6*sin(P.x*.047);
    float streak=smoothstep(.82,1.0,sin(streakPhase))*smoothstep(.62,1.05,sin(P.x*.043-TimeSec*1.25+y*.031))*(1.-smoothstep(.55,.98,abs(y)/w));
    float phase=(P.x+TimeSec*21.)*.091+y*.11+1.7*sin(y*.13+P.x*.037);
    float wave=sin(phase)+.57*sin(phase*1.67-y*.22+TimeSec*.52);
    float glint=smoothstep(1.17,1.48,wave)*(1.-smoothstep(.18,1.1,fwidth(phase)));
"""

def running_brook(folder, sky):
    ed=u.EditorAssetLibrary;me=u.MaterialEditingLibrary
    name='M_RunningBrook';path=folder+'/'+name
    mat=ed.load_asset(path) if ed.does_asset_exist(path) else u.AssetToolsHelpers.get_asset_tools().create_asset(name,folder,u.Material,u.MaterialFactoryNew())
    me.delete_all_material_expressions(mat)
    mat.set_editor_property('blend_mode',u.BlendMode.BLEND_TRANSLUCENT)
    mat.set_editor_property('translucency_lighting_mode',u.TranslucencyLightingMode.TLM_SURFACE_PER_PIXEL_LIGHTING)
    mat.set_editor_property('tangent_space_normal',False)
    mat.set_editor_property('two_sided',True)
    def node(typ):return me.create_material_expression(mat,typ)
    def bind(src,dst,pin):assert me.connect_material_expressions(src,'',dst,pin),(dst.get_name(),pin)
    def prop(src,dst):assert me.connect_material_property(src,'',dst),dst
    def world():return node(u.MaterialExpressionWorldPosition)
    def clock():return node(u.MaterialExpressionTime)
    def eye():return node(u.MaterialExpressionCameraVectorWS)
    def skymap():
        tex=node(u.MaterialExpressionTextureObject);tex.texture=sky;return tex
    # 每个自定义节点各用一套独立的源节点，共用同一个源节点时连接会丢失。
    def custom(kind,code,sources):
        s=node(u.MaterialExpressionCustom);pins=[]
        for key in sources:
            pin=u.CustomInput();pin.set_editor_property('input_name',key);pins.append(pin)
        s.set_editor_property('inputs',pins);s.set_editor_property('output_type',kind);s.set_editor_property('code',code)
        for key,make in sources.items():bind(make(),s,key)
        return s
    stones=','.join('float3(%s,%s,%s)'%s for s in wake_stones)
    normal=custom(u.CustomMaterialOutputType.CMOT_FLOAT3,NORMAL+'    return nrm;\n',{'P':world,'TimeSec':clock})
    prop(normal,u.MaterialProperty.MP_NORMAL)
    shared=(NORMAL+SHARED).replace('STONES',stones)
    color=custom(u.CustomMaterialOutputType.CMOT_FLOAT3,shared+"""
        float3 reflected=reflect(-dir,nrm);
        float2 uv=float2(frac(.56+3.*atan2(reflected.y,reflected.x)/6.28318),clamp(.77-reflected.z*.53,.12,.91));
        float3 skyc=Texture2DSampleLevel(SkyMap,SkyMapSampler,uv,2.).rgb;
        float3 shade=lerp(float3(.05,.19,.30),float3(.13,.28,.26),shallow);
        float3 c=lerp(shade,skyc*.60,grazing)*bridge+foam*float3(.55,.62,.60)+streak*float3(.36,.46,.50);
        c+=float3(.22,.20,.14)*glint*(.2+.8*shallow)*bridge;
        return c;
    """,{'P':world,'V':eye,'TimeSec':clock,'SkyMap':skymap})
    alpha=custom(u.CustomMaterialOutputType.CMOT_FLOAT1,shared+"""
        return saturate(lerp(.56,.20,shallow)+grazing*.22+foam*.30+streak*.26);
    """,{'P':world,'V':eye,'TimeSec':clock})
    # 水色以自发光为主：底色只留一点受光，避免强斜阳把水面打成一片白。
    dim=node(u.MaterialExpressionMultiply);bind(color,dim,'A');dim.set_editor_property('const_b',.11)
    prop(dim,u.MaterialProperty.MP_BASE_COLOR)
    # 原画天空给镜面一个稳定色源；直接光仍由 UE 光源和波面法线计算。
    mul=node(u.MaterialExpressionMultiply);bind(color,mul,'A');mul.set_editor_property('const_b',.34)
    prop(mul,u.MaterialProperty.MP_EMISSIVE_COLOR)
    fade=node(u.MaterialExpressionDepthFade);fade.set_editor_property('fade_distance_default',5.)
    bind(alpha,fade,'Opacity');prop(fade,u.MaterialProperty.MP_OPACITY)
    rough=node(u.MaterialExpressionConstant);rough.r=.55;prop(rough,u.MaterialProperty.MP_ROUGHNESS)
    spec=node(u.MaterialExpressionConstant);spec.r=.20;prop(spec,u.MaterialProperty.MP_SPECULAR)
    me.recompile_material(mat);ed.save_loaded_asset(mat,False)
    return mat
