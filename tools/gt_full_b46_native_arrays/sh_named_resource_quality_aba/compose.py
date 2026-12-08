"""Exact anchored extension of historical authored named-resource fixture.
Keep original shader, resource upload, swap logic, expected values and tolerance.
One material and two texture/constant-buffer objects across all three arms.
"""
from pathlib import Path
import sys
s=Path(sys.argv[1]).read_text()
def once(a,b):
    global s
    if s.count(a)!=1:raise ValueError("named_quality_aba_anchor")
    s=s.replace(a,b,1)
once('    [Serializable] sealed class Report {',r'''    [Serializable] sealed class Reading {
        public int seed,mode,quality,anisoA,anisoB,filterA,filterB;
        public float[] actual;
    }
    [Serializable] sealed class Arm {
        public int arm,quality;
        public Row[] rows;
        public List<Reading> readings=new List<Reading>();
    }
    [Serializable] sealed class Report {''')
once('        public Row[] rows=Enumerable.Range(0,Modes).Select(i=>new Row{mode=i}).ToArray();','''        public Row[] rows=Enumerable.Range(0,Modes).Select(i=>new Row{mode=i}).ToArray();
        public List<Arm> arms=new List<Arm>();
        public int initialQuality;
        public int[] initialAniso=new int[2];
        public bool qualityRestored,sameManagedResourceObjects;
''')
once('        var tex=new Texture2D[2];var buffers=new ComputeBuffer[2];','''        var tex=new Texture2D[2];var buffers=new ComputeBuffer[2];
        var quality=QualitySettings.anisotropicFiltering;r.initialQuality=(int)quality;''')
once('                buffers[i]=new ComputeBuffer(1,16,ComputeBufferType.Constant);','''                buffers[i]=new ComputeBuffer(1,16,ComputeBufferType.Constant);
                r.initialAniso[i]=tex[i].anisoLevel;
                Need(tex[i].mipmapCount==1&&tex[i].graphicsFormat==UnityEngine.Experimental.Rendering.GraphicsFormat.R32G32B32A32_SFloat);
''')
once('            for(int k=0;k<Seeds;k++){','''            Need(quality==AnisotropicFiltering.ForceEnable&&r.initialAniso.SequenceEqual(new[]{1,1}));
            var originalMat=m;var originalTex=(Texture2D[])tex.Clone();var originalBuffers=(ComputeBuffer[])buffers.Clone();
            for(int arm=0;arm<3;arm++){
                var qQuality=arm==1?AnisotropicFiltering.Disable:quality;
                QualitySettings.anisotropicFiltering=qQuality;
                Need(QualitySettings.anisotropicFiltering==qQuality);
                r.rows=Enumerable.Range(0,Modes).Select(i=>new Row{mode=i}).ToArray();
                var observation=new Arm{arm=arm,quality=(int)qQuality,rows=r.rows};
                r.arms.Add(observation);
            for(int k=0;k<Seeds;k++){''')
once('                    Vector4 actual=read.GetPixel(0,0),want=Expected(p,tint,mode);','''                    Vector4 actual=read.GetPixel(0,0),want=Expected(p,tint,mode);
                    Need(QualitySettings.anisotropicFiltering==qQuality&&tex[0].anisoLevel==r.initialAniso[0]&&tex[1].anisoLevel==r.initialAniso[1]);
                    var values=new[]{actual.x,actual.y,actual.z,actual.w};Need(values.All(Finite));
                    observation.readings.Add(new Reading{seed=k,mode=mode,quality=(int)QualitySettings.anisotropicFiltering,anisoA=tex[0].anisoLevel,anisoB=tex[1].anisoLevel,filterA=(int)tex[0].filterMode,filterB=(int)tex[1].filterMode,actual=values});''')
once('            r.compileErrors=ShaderUtil.ShaderHasError(sh)?1:0;r.phase="complete";','''                Need(observation.readings.Count==Seeds*Modes);
                Need(Object.ReferenceEquals(originalMat,m)&&Enumerable.Range(0,2).All(i=>Object.ReferenceEquals(originalTex[i],tex[i])&&Object.ReferenceEquals(originalBuffers[i],buffers[i])));
            }
            r.sameManagedResourceObjects=true;
            r.compileErrors=ShaderUtil.ShaderHasError(sh)?1:0;Need(r.compileErrors==0&&r.arms.Count==3);r.phase="complete";'''.replaceAll("Object.ReferenceEquals","System.Object.ReferenceEquals"))
once('        }catch(Exception){}finally{\n            RenderTexture.active=old;','''        }catch(Exception){}finally{
            QualitySettings.anisotropicFiltering=quality;r.qualityRestored=QualitySettings.anisotropicFiltering==quality;
            RenderTexture.active=old;''')
once('EditorApplication.Exit(r.phase=="complete"&&r.cleanup?0:1);','EditorApplication.Exit(r.phase=="complete"&&r.cleanup&&r.qualityRestored&&r.sameManagedResourceObjects?0:1);')
Path(sys.argv[2]).write_text(s)
