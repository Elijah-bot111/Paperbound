"""整圈天空的云层和星光用方向采样，从岛底、崖边或岛顶都连贯。"""
import unreal as u
def build(folder,night):
    name='M_IsleNight' if night else 'M_IsleDay';ed=u.EditorAssetLibrary;mel=u.MaterialEditingLibrary
    m=ed.load_asset(folder+'/'+name) if ed.does_asset_exist(folder+'/'+name) else u.AssetToolsHelpers.get_asset_tools().create_asset(name,folder,u.Material,u.MaterialFactoryNew())
    mel.delete_all_material_expressions(m);m.set_editor_property('two_sided',True);m.set_editor_property('shading_model',u.MaterialShadingModel.MSM_UNLIT)
    shade=mel.create_material_expression(m,u.MaterialExpressionCustom);pins=[]
    for pin_name in ('P','Eye','T'):
        pin=u.CustomInput();pin.set_editor_property('input_name',pin_name);pins.append(pin)
    shade.set_editor_property('inputs',pins);shade.set_editor_property('output_type',u.CustomMaterialOutputType.CMOT_FLOAT3)
    shade.set_editor_property('code',"""
    struct Noise {
        float hash(float3 p){p=frac(p*.1031);p+=dot(p,p.yzx+33.33);return frac((p.x+p.y)*p.z);}
        float n(float3 p){float3 a=floor(p),b=frac(p);b=b*b*(3.-2.*b);return lerp(lerp(lerp(hash(a),hash(a+float3(1,0,0)),b.x),lerp(hash(a+float3(0,1,0)),hash(a+float3(1,1,0)),b.x),b.y),lerp(lerp(hash(a+float3(0,0,1)),hash(a+float3(1,0,1)),b.x),lerp(hash(a+float3(0,1,1)),hash(a+1),b.x),b.y),b.z);}
    } g;
    float3 d=normalize(P-Eye);
    // 白昼是金色黄昏：地平线暖桃色，向上过渡到薰衣草紫，再升到矢车菊蓝。
    float3 base=lerp(LOW,MID,smoothstep(-.06,.26,d.z));
    base=lerp(base,HIGH,smoothstep(.22,.82,d.z));
    float sun=dot(d,normalize(float3(.52,-.78,.32)));
    float glow=pow(saturate(sun),5.);
    // 高空云絮：云体比天空亮、云腹比天空暗，才不会和天色混成一片。
    float3 q=d*float3(6.4,6.4,12.)+float3(4.2,3.3,1.4);
    float f=g.n(q)*.57+g.n(q*2.1)*.24+g.n(q*4.3)*.13+g.n(q*8.4)*.06;
    float cloud=smoothstep(.45,.59,f);
    float light=saturate(.45+2.6*(f-.52));
    float3 sky=lerp(base,lerp(SHADOW,LIGHT+float3(.22,.08,-.06)*glow,light),cloud*.86);
    // 地平线积云带：沿方位角展开的云团，云脚压在地平线上，云顶被斜阳照亮。
    float3 q2=float3(normalize(d.xy+float2(1e-5,0.))*2.5,d.z*7.5+.7);
    float fc=g.n(q2)*.52+g.n(q2*2.3)*.30+g.n(q2*5.1)*.18;
    float band=smoothstep(.49,.62,fc)*(1.-smoothstep(.06,.42,d.z));
    float lit2=saturate(.35+2.6*(fc-.50));
    sky=lerp(sky,lerp(CUMSHADE,CUMLIT,lit2),band*.88);
    sky+=float3(1.,.60,.32)*glow*HAZE;
    EXTRA
    return sky;
    """.replace('LOW','float3(.090,.100,.150)' if night else 'float3(.160,.140,.180)').replace('MID','float3(.040,.050,.110)' if night else 'float3(.091,.106,.331)').replace('HIGH','float3(.010,.014,.055)' if night else 'float3(.060,.084,.376)').replace('SHADOW','float3(.070,.075,.130)' if night else 'float3(.120,.115,.225)').replace('LIGHT','float3(.150,.140,.180)' if night else 'float3(.500,.300,.315)').replace('CUMSHADE','float3(.060,.062,.095)' if night else 'float3(.096,.083,.125)').replace('CUMLIT','float3(.125,.120,.145)' if night else 'float3(.206,.149,.166)').replace('HAZE','0.' if night else '.05').replace('EXTRA',"""
    float3 t=d*230.;float star=step(.979,g.hash(floor(t)))*pow(saturate(1.-2.*length(frac(t)-.5)),2.);sky+=float3(1.,.83,.57)*star*2.2;float moon=dot(d,normalize(float3(.64,.44,.53)));sky+=float3(.35,.29,.18)*smoothstep(.9986,.99885,moon);
    """ if night else """
    sky+=float3(.30,.22,.11)*smoothstep(.997,.9988,sun);
    // 云海固定在岛外的世界高度，行走、绕岛或拉远时均有不同的视差。
    if(d.z<-.012){
        [unroll] for(int layer=0;layer<2;layer++){
            float dist=((-640.+layer*315.)-Eye.z)/d.z;
            if(dist>0.){
                float2 hit=Eye.xy+d.xy*dist;
                float edge=length((hit-float2(450.,25.))/float2(3440.,3080.));
                float3 uv=float3((hit+float2(T*5.,T*-1.8))*.00055*(1.+layer*.46),layer*8.+1.4);
                float f0=g.n(uv)*.53+g.n(uv*2.1)*.30+g.n(uv*4.1)*.12+g.n(uv*8.3)*.05;
                float mask=smoothstep(.38+layer*.04,.58+layer*.04,f0)*smoothstep(.99,1.38,edge)*(1.-smoothstep(22000.,70000.,dist));
                float lit=saturate(.43+1.9*(f0-.43)+1.7*(f0-g.n(uv+float3(.22,-.25,0.))));
                sky=lerp(sky,lerp(float3(.09,.085,.19),float3(.30,.21,.22),lit),mask*.92);
            }
        }
    }
    """))
    pos=mel.create_material_expression(m,u.MaterialExpressionWorldPosition)
    mel.connect_material_expressions(mel.create_material_expression(m,u.MaterialExpressionCameraPositionWS),'',shade,'Eye')
    mel.connect_material_expressions(mel.create_material_expression(m,u.MaterialExpressionTime),'',shade,'T')
    mel.connect_material_expressions(pos,'',shade,'P');mel.connect_material_property(shade,'',u.MaterialProperty.MP_EMISSIVE_COLOR)
    mel.recompile_material(m);ed.save_loaded_asset(m);return m
def cascade(folder):
    ed=u.EditorAssetLibrary;mel=u.MaterialEditingLibrary;name='M_IsleFalls'
    m=ed.load_asset(folder+'/'+name) if ed.does_asset_exist(folder+'/'+name) else u.AssetToolsHelpers.get_asset_tools().create_asset(name,folder,u.Material,u.MaterialFactoryNew())
    mel.delete_all_material_expressions(m);m.set_editor_property('two_sided',True)
    m.set_editor_property('shading_model',u.MaterialShadingModel.MSM_UNLIT);m.set_editor_property('blend_mode',u.BlendMode.BLEND_TRANSLUCENT)
    pos=mel.create_material_expression(m,u.MaterialExpressionWorldPosition);time=mel.create_material_expression(m,u.MaterialExpressionTime)
    for kind,code,prop in [(u.CustomMaterialOutputType.CMOT_FLOAT3,"float q=P.y*.09+.62*sin(P.z*.021+T*2.6)+.35*sin(P.z*.043+P.y*.07+T*1.2);float f=.5+.5*sin(q)*sin(q*.4+P.z*.024+T*3.4);return lerp(float3(.075,.21,.21),float3(.60,.70,.67),smoothstep(.16,.90,f)*lerp(.28,1.,smoothstep(30.,165.,-P.z)));",u.MaterialProperty.MP_EMISSIVE_COLOR),(u.CustomMaterialOutputType.CMOT_FLOAT1,"float flow=.48+.28*sin(P.y*.066+sin(P.z*.017+T*2.3))+.22*sin(P.y*.16+P.z*.009+T*.9);float bottom=-465.+85.*sin(P.y*.056)+35.*sin(P.y*.117);return (.22+.50*flow)*smoothstep(bottom,bottom+250.,P.z);",u.MaterialProperty.MP_OPACITY)]:
        op=mel.create_material_expression(m,u.MaterialExpressionCustom);pins=[]
        for n in ['P','T']:
            pin=u.CustomInput();pin.set_editor_property('input_name',n);pins.append(pin)
        op.set_editor_property('inputs',pins);op.set_editor_property('output_type',kind);op.set_editor_property('code',code)
        mel.connect_material_expressions(pos,'',op,'P');mel.connect_material_expressions(time,'',op,'T');mel.connect_material_property(op,'',prop)
    mel.recompile_material(m);ed.save_loaded_asset(m);return m
