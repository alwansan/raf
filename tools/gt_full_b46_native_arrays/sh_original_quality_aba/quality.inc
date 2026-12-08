// Bounded private diagnostic only: same native Pass0 clone/mesh/target.
    static int SHQualityWitness=-1;
    static string SHQualityTexState(Texture t){
        if(t==null)return "";
        return string.Join("|",new[]{((int)t.filterMode).ToString(),t.anisoLevel.ToString(),((int)t.wrapModeU).ToString(),((int)t.wrapModeV).ToString(),((int)t.wrapModeW).ToString(),t.mipMapBias.ToString("R",System.Globalization.CultureInfo.InvariantCulture),t.width.ToString(),t.height.ToString(),((int)t.dimension).ToString()});
    }
    static void SHQualityWrite(string root,string key,string tag,Color[] px){
        Need(px.Length==Side*Side);
        using(var f=new BinaryWriter(new FileStream(Path.Combine(root,key+"-"+tag+".bin"),FileMode.CreateNew,FileAccess.Write))){
            foreach(var c in px){Need(SHFinite(c));f.Write(c.r);f.Write(c.g);f.Write(c.b);f.Write(c.a);}
        }
    }
    static void SHQualityProbe(Camera cam,MeshRenderer a,MeshRenderer b,Material native,Texture2D read,int band,int arm,int step,Color[] first,Color[] clear,Color[] geometry){
        Need(SHQualityWitness>=0&&SHQualityWitness<3&&native.passCount==1&&SystemInfo.graphicsDeviceType==GraphicsDeviceType.Vulkan);
        var rt=cam.targetTexture;var active=RenderTexture.active;var am=a.sharedMaterials;var bm=b.sharedMaterials;
        bool ae=a.enabled,be=b.enabled;int mask=cam.cullingMask;var original=QualitySettings.anisotropicFiltering;
        Need((int)original>=0&&(int)original<=2&&ae&&be&&am.All(x=>x==native)&&bm.All(x=>x==native));
        var alternate=original==AnisotropicFiltering.Disable?AnisotropicFiltering.ForceEnable:AnisotropicFiltering.Disable;
        var projection=cam.projectionMatrix;var view=cam.worldToCameraMatrix;
        var ta=a.transform.localToWorldMatrix;var tb=b.transform.localToWorldMatrix;
        var ma=a.GetComponent<MeshFilter>().sharedMesh;var mb=b.GetComponent<MeshFilter>().sharedMesh;
        var materialShader=native.shader;var keywords=native.shaderKeywords;int queue=native.renderQueue;bool inst=native.enableInstancing;
        var names=native.GetTexturePropertyNames();Need(names.Length<=128&&names.Distinct().Count()==names.Length);
        var textures=names.Select(n=>native.GetTexture(n)).ToArray();var states=textures.Select(SHQualityTexState).ToArray();
        var offsets=names.Select(n=>native.GetTextureOffset(n)).ToArray();var scales=names.Select(n=>native.GetTextureScale(n)).ToArray();
        int bound=0,point=0,linear=0,trilinear=0,other=0,aniso0=0,aniso1=0,anisoHigh=0;
        foreach(var t in textures){
            if(t==null)continue;
            bound++;
            if(t.filterMode==FilterMode.Point)point++;else if(t.filterMode==FilterMode.Bilinear)linear++;else if(t.filterMode==FilterMode.Trilinear)trilinear++;else other++;
            Need(t.anisoLevel>=0&&t.anisoLevel<=16);
            if(t.anisoLevel==0)aniso0++;else if(t.anisoLevel==1)aniso1++;else anisoHigh++;
        }
        Need(rt!=null&&rt.IsCreated()&&rt.width==Side&&rt.height==Side&&rt.antiAliasing==1&&!rt.sRGB&&rt.graphicsFormat==UnityEngine.Experimental.Rendering.GraphicsFormat.R32G32B32A32_SFloat&&read.format==TextureFormat.RGBAFloat);
        bool Stable()=>cam.targetTexture==rt&&cam.projectionMatrix.Equals(projection)&&cam.worldToCameraMatrix.Equals(view)&&cam.cullingMask==mask&&cam.actualRenderingPath==RenderingPath.Forward&&RenderTexture.active==active
            &&a.enabled==ae&&b.enabled==be&&a.sharedMaterials.SequenceEqual(am)&&b.sharedMaterials.SequenceEqual(bm)
            &&a.transform.localToWorldMatrix.Equals(ta)&&b.transform.localToWorldMatrix.Equals(tb)&&a.GetComponent<MeshFilter>().sharedMesh==ma&&b.GetComponent<MeshFilter>().sharedMesh==mb
            &&native.shader==materialShader&&native.renderQueue==queue&&native.enableInstancing==inst&&native.shaderKeywords.SequenceEqual(keywords)
            &&native.GetTexturePropertyNames().SequenceEqual(names)&&Enumerable.Range(0,names.Length).All(i=>native.GetTexture(names[i])==textures[i]&&SHQualityTexState(textures[i])==states[i]&&native.GetTextureOffset(names[i]).Equals(offsets[i])&&native.GetTextureScale(names[i]).Equals(scales[i]));
        string root=Path.Combine(Path.GetDirectoryName(Priv),"sh-quality-probe");Directory.CreateDirectory(root);
        string key=SHQualityWitness+"-"+band+"-"+arm+"-"+step;
        try{
            Need(Stable()&&QualitySettings.anisotropicFiltering==original);
            SHQualityWrite(root,key,"clear",clear);SHQualityWrite(root,key,"geometry",geometry);SHQualityWrite(root,key,"first",first);
            QualitySettings.anisotropicFiltering=alternate;
            Need(QualitySettings.anisotropicFiltering==alternate);
            var changed=DualPixels(cam,a,b,native,read);
            var repeat=DualPixels(cam,a,b,native,read);
            Need(Stable()&&QualitySettings.anisotropicFiltering==alternate);
            SHQualityWrite(root,key,"changed",changed);SHQualityWrite(root,key,"changed-repeat",repeat);
            QualitySettings.anisotropicFiltering=original;
            var restored=DualPixels(cam,a,b,native,read);
            Need(Stable()&&QualitySettings.anisotropicFiltering==original);
            SHQualityWrite(root,key,"restore",restored);
            using(var f=new StreamWriter(new FileStream(Path.Combine(root,key+"-done.txt"),FileMode.CreateNew,FileAccess.Write)))
                f.Write(string.Join(" ",new[]{(int)original,(int)alternate,names.Length,bound,point,linear,trilinear,other,aniso0,aniso1,anisoHigh}.Select(x=>x.ToString(System.Globalization.CultureInfo.InvariantCulture))));
        }finally{
            QualitySettings.anisotropicFiltering=original;cam.targetTexture=rt;cam.cullingMask=mask;a.sharedMaterials=am;b.sharedMaterials=bm;a.enabled=ae;b.enabled=be;RenderTexture.active=active;
        }
    }
