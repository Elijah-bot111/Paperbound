import unreal as u
def building_material(root,folder,palette):
    a=u.AssetToolsHelpers.get_asset_tools();e=u.EditorAssetLibrary;mel=u.MaterialEditingLibrary
    for name in ('BuildingStrokes','BuildingTypes'):
        t=u.AssetImportTask();t.filename=str(root/(name+'.png'));t.destination_path=folder;t.automated=True;t.replace_existing=True;t.save=True;a.import_asset_tasks([t])
    lut=e.load_asset(folder+'/BuildingTypes');lut.set_editor_property('srgb',False);lut.set_editor_property('filter',u.TextureFilter.TF_NEAREST);lut.set_editor_property('mip_gen_settings',u.TextureMipGenSettings.TMGS_NO_MIPMAPS);e.save_loaded_asset(lut,False)
    m=e.load_asset(folder+'/M_BuildingWash') if e.does_asset_exist(folder+'/M_BuildingWash') else a.create_asset('M_BuildingWash',folder,u.Material,u.MaterialFactoryNew())
    mel.delete_all_material_expressions(m);m.set_editor_property('two_sided',True)
    def node(cls):return mel.create_material_expression(m,cls)
    typ=node(u.MaterialExpressionTextureSample);typ.set_editor_property('texture',lut);typ.set_editor_property('sampler_type',u.MaterialSamplerType.SAMPLERTYPE_LINEAR_COLOR)
    base=node(u.MaterialExpressionTextureSample);base.set_editor_property('texture',palette)
    obj=node(u.MaterialExpressionTextureObject);obj.set_editor_property('texture',e.load_asset(folder+'/BuildingStrokes'))
    shader=node(u.MaterialExpressionCustom);args=[]
    for name in ('T','P','N','K','Pigment'):
        inp=u.CustomInput();inp.set_editor_property('input_name',name);args.append(inp)
    shader.set_editor_property('inputs',args);shader.set_editor_property('output_type',u.CustomMaterialOutputType.CMOT_FLOAT3)
    shader.set_editor_property('code',"""
float k=min(7.,floor(K*8.));float3 n=abs(N);
float2 tex=n.z>max(n.x,n.y)?P.xy:(n.x>n.y?float2(P.y,-P.z):float2(P.x,-P.z));
float2 pitch=k<.5?float2(29,103):(k<1.5?float2(29,33):float2(57,47));
float2 uv=(float2(fmod(k,4.),floor(k/4.))+.02+.96*frac(tex/pitch))/float2(4.,2.);
float3 ink=Texture2DSample(T,TSampler,uv).rgb;
return lerp(Pigment*(.72+1.1*dot(ink,float3(.32,.53,.15))),ink,k==4.? .32:.48);
""")
    for expr,out,name in [(obj,'','T'),(node(u.MaterialExpressionWorldPosition),'','P'),(node(u.MaterialExpressionPixelNormalWS),'','N'),(typ,'R','K'),(base,'RGB','Pigment')]:
        assert mel.connect_material_expressions(expr,out,shader,name),name
    # 建筑不再自发光：颜色只进底色通道，由场景灯光决定明暗。
    for strength,prop in [(.92,u.MaterialProperty.MP_BASE_COLOR)]:
        mul=node(u.MaterialExpressionMultiply);mul.set_editor_property('const_b',strength);mel.connect_material_expressions(shader,'',mul,'A');mel.connect_material_property(mul,'',prop)
    mel.recompile_material(m);e.save_loaded_asset(m,False);return m
