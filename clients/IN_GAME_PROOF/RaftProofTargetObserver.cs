// Independent diagnostic observation only. Never moves the camera, changes
// the renderer/material, forces visibility, loads scenes or alters gameplay.
// The build-scene processor attaches this to the exact authenticated target
// in the in-memory build copy, not to any original on-disk game scene.
using UnityEngine;
using UnityEngine.Rendering;
using UnityEngine.SceneManagement;

namespace RaftIndependentProof
{
    [DisallowMultipleComponent]
    public sealed class RaftProofTargetObserver : MonoBehaviour
    {
        public string runId;
        public int expectedBuildIndex;
        public MeshRenderer expectedRenderer;
        public MeshFilter expectedFilter;
        public Mesh expectedMesh;
        public Material expectedMaterial;
        public Shader expectedShader;
        public string[] expectedKeywords;
        public Texture[] expectedTextures;
        public string[] texturePropertyNames;
        public Vector2[] expectedTextureScales, expectedTextureOffsets;
        private int lastFrame = -1, lastCamera, consecutive, observations, failures;
        private bool reported, renderPending;
        private int pendingFrame, pendingCamera;

        private bool BindingExact()
        {
            if (!expectedRenderer || !expectedFilter || !expectedMesh ||
                !expectedMaterial || !expectedShader || expectedRenderer.gameObject != gameObject ||
                expectedFilter.gameObject != gameObject || !isActiveAndEnabled ||
                !expectedRenderer.enabled || !gameObject.activeInHierarchy ||
                gameObject.scene.buildIndex != expectedBuildIndex ||
                expectedFilter.sharedMesh != expectedMesh || expectedMesh.vertexCount != 12 ||
                expectedRenderer.forceRenderingOff || expectedRenderer.shadowCastingMode == ShadowCastingMode.ShadowsOnly)
                return false;
            var materials = expectedRenderer.sharedMaterials;
            if (materials.Length != 1 || materials[0] != expectedMaterial ||
                materials[0].shader != expectedShader || !expectedShader.isSupported ||
                expectedMaterial.passCount <= 0 || expectedShader.name != "Hidden/WM01/FifthFullDiagnostic")
                return false;
            var actualKeywords = expectedMaterial.shaderKeywords;
            System.Array.Sort(actualKeywords, System.StringComparer.Ordinal);
            if (expectedKeywords == null || actualKeywords.Length != expectedKeywords.Length)
                return false;
            for (int i = 0; i < actualKeywords.Length; i++)
                if (actualKeywords[i] != expectedKeywords[i]) return false;
            if (texturePropertyNames == null || texturePropertyNames.Length != 9 ||
                expectedTextures == null || expectedTextures.Length != 9 ||
                expectedTextureScales == null || expectedTextureScales.Length != 9 ||
                expectedTextureOffsets == null || expectedTextureOffsets.Length != 9) return false;
            for (int i = 0; i < 9; i++)
            {
                string n = texturePropertyNames[i];
                if (!expectedMaterial.HasProperty(n) ||
                    expectedMaterial.GetTexture(n) != expectedTextures[i] ||
                    expectedMaterial.GetTextureScale(n) != expectedTextureScales[i] ||
                    expectedMaterial.GetTextureOffset(n) != expectedTextureOffsets[i]) return false;
            }
            return true;
        }

        private void OnEnable()
        {
            Camera.onPostRender += PostRender;
            Debug.Log("RAFT_PROOF_TARGET_OBSERVER_READY run=" + runId);
        }

        private void OnDisable()
        {
            Camera.onPostRender -= PostRender;
            renderPending = false;
            consecutive = 0;
        }

        private void OnWillRenderObject()
        {
            var cam = Camera.current;
            if (reported || !cam || cam.cameraType != CameraType.Game || !cam.isActiveAndEnabled ||
                !cam.gameObject.activeInHierarchy || cam.targetTexture != null ||
                cam.pixelWidth <= 0 || cam.pixelHeight <= 0) return;
            // Only a real camera's callback for this exact object. This is
            // visibility/submission evidence, not a GPU draw or pixel proof.
            if (Application.platform != RuntimePlatform.Android ||
                SystemInfo.graphicsDeviceType != GraphicsDeviceType.Vulkan || !BindingExact())
            {
                if (++failures == 1) Debug.Log("RAFT_PROOF_TARGET_BINDING_REJECTED run=" + runId);
                consecutive = 0;
                return;
            }
            var p = cam.WorldToViewportPoint(expectedRenderer.bounds.center);
            if (float.IsNaN(p.x) || float.IsNaN(p.y) || float.IsNaN(p.z) ||
                float.IsInfinity(p.x) || float.IsInfinity(p.y) || float.IsInfinity(p.z) ||
                p.x < 0 || p.x > 1 || p.y < 0 || p.y > 1 || p.z <= cam.nearClipPlane || p.z >= cam.farClipPlane)
                return;
            pendingFrame = Time.frameCount;
            pendingCamera = cam.GetInstanceID();
            renderPending = true;
        }

        private void PostRender(Camera cam)
        {
            if (!renderPending || reported || !cam || pendingFrame != Time.frameCount ||
                pendingCamera != cam.GetInstanceID()) return;
            renderPending = false;
            if (!BindingExact()) { consecutive = 0; return; }
            int frame = Time.frameCount, camera = cam.GetInstanceID();
            if (frame == lastFrame) return;
            consecutive = frame == lastFrame + 1 && camera == lastCamera ? consecutive + 1 : 1;
            lastFrame = frame;
            lastCamera = camera;
            observations++;
            if (observations == 1)
                Debug.Log("RAFT_PROOF_TARGET_CAMERA_SUBMISSION run=" + runId +
                          " android=true vulkan=true exactBindings=true cameraGame=true");
            if (consecutive >= 30)
            {
                reported = true;
                Debug.Log("RAFT_PROOF_TARGET_STABLE_CALLBACKS run=" + runId +
                          " consecutiveFrames=" + consecutive + " exactBindings=true " +
                          " fullOriginalScene=true actualGameCamera=true gpuDrawVerified=false pixelProof=false");
            }
        }
    }
}
