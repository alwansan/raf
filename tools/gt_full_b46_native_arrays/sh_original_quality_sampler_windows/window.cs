    static Color[] SHQualityWindowPixels(Camera cam,MeshRenderer a,MeshRenderer b,Material native,Texture2D read,int band,int arm,int step,string tag,int quality=-1){
        Need(SHQualityWitness>=0&&SHQualityWitness<3&&band>=1&&band<=2&&arm>=0&&arm<=1&&step>=0&&step<=2
            &&new[]{"first","changed","changed-repeat","restore"}.Contains(tag)&&native.passCount==1);
        string root=Path.Combine(Path.GetDirectoryName(Priv),"quality-sampler-windows");
        string key=SHQualityWitness+"-"+band+"-"+arm+"-"+step+"-"+tag;
        string marker=Path.Combine(root,"marker"),tmp=marker+".tmp",done=Path.Combine(root,key+".done");
        Need(Directory.Exists(root)&&!File.Exists(marker)&&!File.Exists(tmp)&&!File.Exists(done));
        try{
            using(var f=new StreamWriter(new FileStream(tmp,FileMode.CreateNew,FileAccess.Write),new System.Text.UTF8Encoding(false)))f.Write(key+"\n");
            File.Move(tmp,marker);
            if(quality>=0){Need(quality<=2);QualitySettings.anisotropicFiltering=(AnisotropicFiltering)quality;Need((int)QualitySettings.anisotropicFiltering==quality);}
            var pixels=DualPixels(cam,a,b,native,read);
            Need(File.ReadAllText(marker)==key+"\n"&&cam.actualRenderingPath==RenderingPath.Forward);
            using(var f=new FileStream(done,FileMode.CreateNew,FileAccess.Write))f.WriteByte(1);
            return pixels;
        }finally{
            if(File.Exists(marker))File.Delete(marker);
            if(File.Exists(tmp))File.Delete(tmp);
        }
    }
