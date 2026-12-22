using UnityEngine;
namespace UltimateWater {
    public class WaterCamera : MonoBehaviour {
        public enum Mode {DefaultQueue,BeforeImageEffectsOpaque,ImageEffectForward,ImageEffectDeferred}
        public Mode _RenderMode=Mode.ImageEffectDeferred;
        public bool _RenderWaterDepth=false;
    }
}
