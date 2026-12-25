using UnityEngine;
namespace UltimateWater {
    public enum WaterGeometryType { Auto,RadialGrid,ProjectionGrid,UniformGrid,QuadGeometry }
    public class WaterMaterials { public Material SurfaceMaterial,SurfaceBackMaterial; }
    public class Water : MonoBehaviour { public WaterMaterials Materials=new WaterMaterials(); }
    public enum WaterRenderMode {DefaultQueue,BeforeImageEffectsOpaque,ImageEffectForward,ImageEffectDeferred}
    public class WaterCamera : MonoBehaviour {
        public Water MainWater,ContainingWater;
        public WaterGeometryType GeometryType;
        public enum Mode {DefaultQueue,BeforeImageEffectsOpaque,ImageEffectForward,ImageEffectDeferred}
        public Mode _RenderMode=Mode.ImageEffectDeferred;
        public bool _RenderWaterDepth=false;
        public int rebuilds;
        public WaterRenderMode RenderMode {
            get { return (WaterRenderMode)_RenderMode; }
            set { _RenderMode=(Mode)value; ++rebuilds; }
        }
        public bool RenderWaterDepth {
            get {return _RenderWaterDepth;}
            set {_RenderWaterDepth=value;}
        }
    }
}
namespace UnityEngine.PostProcessing {
    public class PostProcessingBehaviour : MonoBehaviour {
        void OnPreCull(){GetComponent<Camera>().depthTextureMode=DepthTextureMode.DepthNormals;}
        void OnDisable(){GetComponent<Camera>().depthTextureMode=DepthTextureMode.None;}
    }
}
