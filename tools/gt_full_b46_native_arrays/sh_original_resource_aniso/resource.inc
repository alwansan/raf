// Isolated original-derived source texture objects only; no persistent asset edits.
// Quality Enable retains the texture-local anisotropic level. Group aliases by object.
    static string SHResourceOtherState(Texture t){
        if(t==null)return "";
        var p=SHQualityTexState(t).Split('|');Need(p.Length==9);
        return string.Join("|",p.Where((v,i)=>i!=1).ToArray());
    }
    static void SHResourceAnisoProbe(Camera cam,MeshRenderer a,MeshRenderer b,Material native,Texture2D read,int band,int arm,int step,Texture[] textures,Func<bool> stable,Func<bool> stableExceptAniso){
        if(band!=1||step!=0)return;
        Need(SHQualityWitness>=0&&SHQualityWitness<3&&arm>=0&&arm<=1);
        var quality=QualitySettings.anisotropicFiltering;
        Need(quality==AnisotropicFiltering.ForceEnable&&stable());
        var bound=textures.Where(t=>t!=null).ToArray();
        var distinct=bound.Distinct().ToArray();
        Need(distinct.Length>=1&&distinct.Length<=8&&bound.Length<=128&&distinct.All(t=>t.anisoLevel==1));
        var levels=distinct.Select(t=>t.anisoLevel).ToArray();
        string root=Path.Combine(Path.GetDirectoryName(Priv),"sh-resource-aniso");
        Directory.CreateDirectory(root);
        string key=SHQualityWitness+"-"+arm;
        void Check(int selected,bool all){
            Need(stableExceptAniso()&&QualitySettings.anisotropicFiltering==AnisotropicFiltering.Enable);
            for(int i=0;i<distinct.Length;i++)Need(distinct[i].anisoLevel==((all||i==selected)?16:levels[i]));
        }
        void Draw(string tag){
            SHQualityWrite(root,key,tag,DualPixels(cam,a,b,native,read));
        }
        void Restore(){
            for(int i=0;i<distinct.Length;i++)distinct[i].anisoLevel=levels[i];
        }
        try{
            QualitySettings.anisotropicFiltering=AnisotropicFiltering.Enable;
            Check(-1,false);Draw("enable");Check(-1,false);Draw("enable-repeat");Check(-1,false);
            Need(stable());
            for(int i=0;i<distinct.Length;i++){
                distinct[i].anisoLevel=16;Check(i,false);Draw("single-"+i);Check(i,false);Draw("single-repeat-"+i);Check(i,false);
                distinct[i].anisoLevel=levels[i];Check(-1,false);Need(stable());Draw("single-restore-"+i);Check(-1,false);Need(stable());
            }
            foreach(var t in distinct)t.anisoLevel=16;
            Check(-1,true);Draw("all");Check(-1,true);Draw("all-repeat");Check(-1,true);
            Restore();Check(-1,false);Need(stable());Draw("all-restore");Check(-1,false);Need(stable());
            QualitySettings.anisotropicFiltering=quality;Need(stable());Draw("force-restore");
            Need(stable()&&QualitySettings.anisotropicFiltering==quality);
            using(var f=new StreamWriter(new FileStream(Path.Combine(root,key+"-done.txt"),FileMode.CreateNew,FileAccess.Write)))
                f.Write(bound.Length+" "+distinct.Length);
        }finally{
            Restore();QualitySettings.anisotropicFiltering=quality;
        }
    }
