// Passive observation for a clean emulator trial. No Unity event dispatch or scene manipulation.
using System;
using System.Collections.Generic;
using System.Reflection;
using UnityEngine;
using UnityEngine.EventSystems;
using UnityEngine.InputSystem;
using UnityEngine.InputSystem.OnScreen;
using UnityEngine.Rendering;
using UnityEngine.SceneManagement;
using UnityEngine.UI;

namespace RaftAndroid.QA
{
    public sealed class RaftTouchWorldWatch : MonoBehaviour
    {
        string token;
        int seq, down, up, renders, lastFrame = -1;
        float next;
        Camera playerCamera;
        Component box;
        readonly List<RaycastResult> hits = new List<RaycastResult>();

        [RuntimeInitializeOnLoadMethod(RuntimeInitializeLoadType.AfterSceneLoad)]
        static void Boot()
        {
            if (Application.platform != RuntimePlatform.Android ||
                SystemInfo.graphicsDeviceType != GraphicsDeviceType.Vulkan) return;
            string id;
            try {
                using (var unity = new AndroidJavaClass("com.unity3d.player.UnityPlayer"))
                using (var activity = unity.GetStatic<AndroidJavaObject>("currentActivity"))
                using (var intent = activity.Call<AndroidJavaObject>("getIntent"))
                    id = intent.Call<string>("getStringExtra", "raftQaTrial");
            } catch (Exception) { return; }
            if (String.IsNullOrEmpty(id) || id.Length != 16 ||
                !System.Text.RegularExpressions.Regex.IsMatch(id, "^[a-f0-9]{16}$")) return;
            var root = new GameObject("QA touch witness");
            DontDestroyOnLoad(root);
            root.AddComponent<RaftTouchWorldWatch>().token = id;
        }

        static object Field(Component c, string name)
        {
            if (!c || c.GetType().Assembly.GetName().Name != "Assembly-CSharp") return null;
            var f = c.GetType().GetField(name, BindingFlags.Public | BindingFlags.NonPublic |
                BindingFlags.Instance | BindingFlags.Static);
            return f == null ? null : f.GetValue(c);
        }

        static Component One(string name)
        {
            var type = Type.GetType(name + ", Assembly-CSharp");
            if (type == null || !typeof(Component).IsAssignableFrom(type)) return null;
            var found = UnityEngine.Object.FindObjectsOfType(type);
            return found.Length == 1 ? found[0] as Component : null;
        }

        static bool Bound(Button b, Component receiver, string method)
        {
            return b && receiver && b.onClick.GetPersistentEventCount() == 1 &&
                b.onClick.GetPersistentTarget(0) == receiver && b.onClick.GetPersistentMethodName(0) == method &&
                b.onClick.GetPersistentListenerState(0) != UnityEngine.Events.UnityEventCallState.Off;
        }

        bool Point(Selectable control, out int x, out int y)
        {
            x = y = 0;
            return control && control.IsInteractable() && Hit(control, false, out x, out y);
        }

        bool Hit(Behaviour control, bool drag, out int x, out int y)
        {
            x = y = 0;
            var es = EventSystem.current;
            if (!control || !control.isActiveAndEnabled ||
                !es || !es.currentInputModule || !es.currentInputModule.isActiveAndEnabled) return false;
            var canvas = control.GetComponentInParent<Canvas>();
            var rect = control.transform as RectTransform;
            if (!canvas || !rect || !canvas.rootCanvas || canvas.rootCanvas.targetDisplay != 0) return false;
            canvas = canvas.rootCanvas;
            Camera cam = canvas.renderMode == RenderMode.ScreenSpaceOverlay ? null : canvas.worldCamera;
            if (canvas.renderMode != RenderMode.ScreenSpaceOverlay && (!cam || !cam.isActiveAndEnabled)) return false;
            var p = RectTransformUtility.WorldToScreenPoint(cam, rect.TransformPoint(rect.rect.center));
            if (!(p.x >= 3 && p.x < Screen.width-3 && p.y >= 3 && p.y < Screen.height-3)) return false;
            int px = Mathf.FloorToInt(p.x), py = Mathf.FloorToInt(p.y);
            for (int dx = -1; dx <= 1; dx++)
            for (int dy = -1; dy <= 2; dy++) {
                hits.Clear();
                es.RaycastAll(new PointerEventData(es) { position = new Vector2(px+dx, py+dy) }, hits);
                if (hits.Count == 0 || !hits[0].gameObject ||
                    (drag ? ExecuteEvents.GetEventHandler<IDragHandler>(hits[0].gameObject) :
                            ExecuteEvents.GetEventHandler<IPointerClickHandler>(hits[0].gameObject)) != control.gameObject)
                    return false;
            }
            x = px; y = Screen.height - 1 - py;
            return true;
        }

        OnScreenStick look;
        int dragStart, dragEnd;
        float yaw;
        bool stickMoved, turned;

        OnScreenStick move;
        Transform deck, walker;
        Vector3 origin, forward;
        bool walking, leftInput, walked;
        int walkStart, released;

        void StartWalk()
        {
            if (!turned || !deck || !walker || !playerCamera || !move || !move.isActiveAndEnabled) return;
            // Reconstruct the initial position in the moving raft's frame each tick.
            origin = deck.InverseTransformPoint(walker.position);
            forward = deck.InverseTransformDirection(playerCamera.transform.forward);
            forward.y = 0;
            if (forward.sqrMagnitude < 0.1f) return;
            forward.Normalize();
            walkStart = renders;
            walking = true;
        }

        void CheckWalk()
        {
            if (!walking || down != 6 || !move || !move.isActiveAndEnabled || !deck || !walker) return;
            var stick = move.control as UnityEngine.InputSystem.Controls.StickControl;
            if (stick == null || !(stick.device is Gamepad pad) || stick != pad.leftStick ||
                !look || look.control != pad.rightStick) return;
            if (up == 5 && stick.ReadValue().y > 0.25f) leftInput = true;
            if (up == 6 && released == 0) released = Time.frameCount;
            if (!leftInput || renders <= walkStart || (released != 0 && Time.frameCount-released > 5)) return;
            Vector3 delta = walker.position - deck.TransformPoint(origin);
            float advance = Vector3.Dot(delta,deck.TransformDirection(forward));
            if (advance >= 0.15f && delta.sqrMagnitude < 9f) walked = true;
        }

        void CheckLook()
        {
            if (!look || !look.isActiveAndEnabled || !playerCamera || down != 5 || turned) return;
            var stick = look.control as UnityEngine.InputSystem.Controls.StickControl;
            if (stick == null || !(stick.device is Gamepad) || stick != ((Gamepad)stick.device).rightStick) return;
            if (up == 4 && stick.ReadValue().x < -0.25f) stickMoved = true;
            if (up == 5 && dragEnd == 0) dragEnd = Time.frameCount;
            if (stickMoved && renders > dragStart && (dragEnd == 0 || Time.frameCount - dragEnd <= 4) &&
                Mathf.Abs(Mathf.DeltaAngle(yaw, playerCamera.transform.eulerAngles.y)) >= 3f) turned = true;
        }

        // Original sharedassets0 material 22, shaders 2424/2440/2442 and
        // globalgamemanagers.assets shader 15. Loaded identity is not draw proof.
        bool inspected;
        static bool Program(Material m, string expected)
        {
            return m && m.shader && m.shader.isSupported && m.passCount > 0 &&
                m.shader.name.Trim() == expected;
        }

        static bool Slot(Material m, string slot, string expected, int size, bool array = false)
        {
            var tex = m.HasProperty(slot) ? m.GetTexture(slot) : null;
            if (!tex || tex.name != expected || tex.width != size || tex.height != size) return false;
            if (!array) return tex is Texture2D;
            var layers = tex as Texture2DArray;
            return layers && layers.depth == 2;
        }

        // Read only the original caches. Calling a lazy material getter here
        // would create a binding that the player may never have used.
        static object DepthField(object owner, string type, string field)
        {
            if (owner == null || owner.GetType().FullName != type ||
                owner.GetType().Assembly.GetName().Name != "Assembly-CSharp") return null;
            var member = owner.GetType().GetField(field, BindingFlags.Instance |
                BindingFlags.Public | BindingFlags.NonPublic);
            return member == null ? null : member.GetValue(owner);
        }

        static void DepthRoute(object owner, string type, string cache, string format, string route)
        {
            var material = DepthField(owner,type,cache) as Material;
            var value = DepthField(owner,type,format);
            if (!material || !(value is RenderTextureFormat fmt) || !material.shader ||
                material.shader.name != "UltimateWater/Depth/Depth Copy") return;
            Debug.Log("RAFT_DEPTH_ROUTE " + route + " " + (int)fmt + " " +
                (material.shader.isSupported ? material.passCount : 0));
        }

        void InspectDepth()
        {
            try {
                const string typeName = "UltimateWater.WaterCamera";
                var type = Type.GetType(typeName + ", Assembly-CSharp");
                if (type == null || !typeof(Component).IsAssignableFrom(type)) return;
                var waterCam = playerCamera.GetComponent(type) as Behaviour;
                if (!waterCam || !waterCam.isActiveAndEnabled) return;
                DepthRoute(waterCam,typeName,"_DepthBlitCopyMaterialCache","_BlendedDepthTexturesFormat","deferred");
                DepthRoute(DepthField(waterCam,typeName,"_DepthModule"),"UltimateWater.DepthModule",
                    "_DepthBlitCache","_BlendedDepthFormat","module");
            } catch (Exception) { Debug.Log("RAFT_DEPTH_UNAVAILABLE"); }
        }

        // Observe the first loaded foundation normal without requesting a CPU copy.
        void InspectSurface(Material m)
        {
            try {
                var normal = m.HasProperty("_Normal") ? m.GetTexture("_Normal") as Texture2D : null;
                if (!normal) return;
                var fmt = normal.graphicsFormat;
                bool srgb = UnityEngine.Experimental.Rendering.GraphicsFormatUtility.IsSRGBFormat(fmt);
                Debug.Log("RAFT_SURFACE " + token + " " + (int)normal.format + " " + (int)fmt +
                    " " + (srgb ? 1 : 0) + " " + normal.width + " " + normal.height +
                    " " + normal.mipmapCount + " " + QualitySettings.GetQualityLevel() +
                    " " + QualitySettings.masterTextureLimit + " " + (int)QualitySettings.shadows +
                    " " + QualitySettings.shadowCascades + " " + (QualitySettings.softParticles ? 1 : 0) +
                    " " + (QualitySettings.realtimeReflectionProbes ? 1 : 0));
            } catch (Exception) { Debug.Log("RAFT_SURFACE_UNAVAILABLE"); }
        }

        // A cross-frame exchange is not evidence of either individual Graphics.Blit.
        System.Collections.IEnumerator ObserveFoam()
        {
            const string owner = "UltimateWater.Water";
            const string module = "UltimateWater.Internal.Foam";
            object previous = null;
            RenderTexture oldA = null, oldB = null;
            int pairs = 0, exchanges = 0, supported = 0, frame = -1;
            Component water = null;
            for (int sample = 0; sample < 12; sample++) {
                yield return null;
                try {
                    if (sample == 0) water = One(owner);
                    if (!water) break;
                    var foam = DepthField(water, owner, "<Foam>k__BackingField");
                    var a = DepthField(foam,module,"_FoamMapA") as RenderTexture;
                    var b = DepthField(foam,module,"_FoamMapB") as RenderTexture;
                    var mat = DepthField(foam,module,"_GlobalFoamSimulationMaterial") as Material;
                    if (Program(mat,"UltimateWater/Foam/Global") && mat.passCount >= 2) supported++;
                    if (!a || !b || a == b || !a.IsCreated() || !b.IsCreated() ||
                        a.width != b.width || a.height != b.height || a.graphicsFormat != b.graphicsFormat)
                        continue;
                    pairs++;
                    if (frame == Time.frameCount - 1 && ReferenceEquals(previous,foam) &&
                        oldA && oldB && oldA == b && oldB == a) exchanges++;
                    oldA = a; oldB = b; previous = foam; frame = Time.frameCount;
                } catch (Exception) { break; }
            }
            Debug.Log("RAFT_FOAM_PAIR " + pairs + " " + exchanges + " " + supported);
        }

        void InspectWorld()
        {
            if (inspected) return;
            inspected = true;
            InspectDepth();
            StartCoroutine(ObserveFoam());
            int raft = 0, fire = 0, badRaft = 0, badFire = 0;
            var sky = RenderSettings.skybox;
            int skyState = !sky ? 0 : Program(sky,"Azure[Sky]/Pixel Dynamic Cloud") ? 1 : 2;
            var materials = Resources.FindObjectsOfTypeAll<Material>();
            if (materials.Length > 16384) { Debug.Log("RAFT_MATERIALS " + token + " LIMIT"); return; }
            foreach (var m in materials) {
                if (!m) continue;
                string name = m.name;
                if (name.EndsWith(" (Instance)", StringComparison.Ordinal))
                    name = name.Substring(0,name.Length-11);
                if (name == "Foundation3") {
                    if (raft == 0) InspectSurface(m);
                    raft++;
                    if (!Program(m,"BlockPaint") ||
                        !Slot(m,"_Diffuse","Foundation3_AlbedoTransparency",1024) ||
                        !Slot(m,"_Normal","Foundation3_Normal",1024) ||
                        !Slot(m,"_MetallicRPaintMaskGSmoothnessA","Foundation3_MetallicSmoothness_PaintMask",1024) ||
                        !Slot(m,"_PatternArray","Tapestry_Array",1024,true)) badRaft++;
                } else if (name == "Fire2" || name == "Fire2_Candle" || name == "Fire2_Candle02" ||
                           name == "Fire2_Smallblobs" || name == "Fire2_Smoke") {
                    fire++;
                    if (!Program(m,name == "Fire2_Smoke" ? "FireParticles_Amplify_AlphaBlended" : "FireParticles_Amplify") ||
                        !Slot(m,"_MainTex","Voronoibasecolor",1024) ||
                        !Slot(m,"_MainTexture","SoftCircle",512)) badFire++;
                } else if (name == "Fire2_Billboard") {
                    // Original sharedassets0 material 284, shader 2429.
                    fire++;
                    if (!Program(m,"BillboardFade") ||
                        !Slot(m,"_Diffuse","Default-Particle",64)) badFire++;
                } else if (name == "Fire3_Glow" || name == "Fire4_Glow") {
                    // Materials 289/290 use a different mask than Fire2.
                    fire++;
                    if (!Program(m,"FireParticles_Amplify") ||
                        !Slot(m,"_MainTex","Voronoibasecolor",1024) ||
                        !Slot(m,"_MainTexture","Default-Particle",64)) badFire++;
                } else if (name == "Glow_Candle") {
                    // Material 291, additive shader 2417.
                    fire++;
                    if (!Program(m,"ParticleShader_Additive") ||
                        !Slot(m,"_MainTex","Default-Particle",64)) badFire++;
                }
            }
            Debug.Log("RAFT_MATERIALS " + token + " " + skyState + " " + raft + " " + badRaft +
                " " + fire + " " + badFire);
        }

        string Gameplay(out int x, out int y)
        {
            x = y = 0;
            if (down == 3 && up == 3) {
                InspectWorld();
                var button = GameObject.Find("RaftAndroidTouchPanel");
                if (button) foreach (var b in button.GetComponentsInChildren<Button>())
                    if (b.name == "Show Xbox" && Point(b,out x,out y)) break;
                return "PLAYABLE";
            }
            if (down == 4 && up == 4) {
                var overlay = GameObject.Find("RaftAndroidOptionalTouchGamepad");
                if (overlay) foreach (var s in overlay.GetComponentsInChildren<OnScreenStick>()) {
                    if (s.name != "Look" || s.controlPath != "<Gamepad>/rightStick" || !Hit(s,true,out x,out y)) continue;
                    look = s;
                    return "LOOK";
                }
            }
            if (turned && down == 5 && up == 5 && renders > dragStart+2) {
                var overlay = GameObject.Find("RaftAndroidOptionalTouchGamepad");
                if (overlay) foreach (var s in overlay.GetComponentsInChildren<OnScreenStick>()) {
                    if (s.name != "Move" || s.controlPath != "<Gamepad>/leftStick" || !Hit(s,true,out x,out y)) continue;
                    move = s;
                    return "TURNED";
                }
            }
            return walked && down == 6 && up == 6 && renders > walkStart+2 ? "WALKED" : "CONTROL";
        }

        void OnEnable() { Camera.onPostRender += Rendered; }
        void OnDisable() { Camera.onPostRender -= Rendered; }
        void Rendered(Camera cam)
        {
            if (playerCamera && playerCamera == cam && Time.frameCount != lastFrame) {
                renders++; lastFrame = Time.frameCount;
            }
        }

        string Observe(out int x, out int y)
        {
            x = y = 0;
            var scene = SceneManager.GetActiveScene();
            if (!scene.isLoaded || scene.buildIndex < 0) return "WAIT";
            if (scene.buildIndex == 0) {
                if (!box || !box.gameObject.activeInHierarchy) {
                    box = One("NewGameBox");
                    if (!box) {
                        var menu = One("StartMenuScreen");
                        Button target = null;
                        foreach (var b in UnityEngine.Object.FindObjectsOfType<Button>()) {
                            if (b.name != "New Game" || !Bound(b,menu,"ShowBox")) continue;
                            if (target) return "AMBIGUOUS";
                            target = b;
                        }
                        return Point(target,out x,out y) ? "OPEN" : "WAIT";
                    }
                }
                var input = Field(box,"inputfield_GameName") as InputField;
                var create = Field(box,"createGameButton") as Button;
                if (!input || !Bound(create,box,"Button_CreateNewGame")) return "WAIT";
                if (input.text.Length == 0)
                    return input.isFocused ? "TYPE" : Point(input,out x,out y) ? "NAME" : "WAIT";
                if (input.text != "RaftProof") return "EDITING";
                if (input.isFocused) return "FINISH";
                if (!object.Equals(Field(box,"multiplayerAllowed"),false)) return "ONLINE";
                return Point(create,out x,out y) ? "CREATE" : "WAIT";
            }
            var net = One("Raft_Network");
            var manager = One("GameManager");
            var loader = Field(net,"loadSceneManager") as Component;
            var load = Field(loader,"loadPanel") as GameObject;
            var wait = Field(loader,"waitPanel") as GameObject;
            if (!object.Equals(Field(loader,"IsGameSceneLoaded"),true) ||
                !object.Equals(Field(loader,"IsLoadingScene"),false) ||
                !object.Equals(Field(loader,"IsLoadingLobbyScene"),false) ||
                !load || load.activeInHierarchy || !wait || wait.activeInHierarchy) return "LOADING";
            var player = Field(net,"localPlayer") as Component;
            var raft = Field(manager,"raftTransform") as Transform;
            var water = Field(manager,"water") as Component;
            var cam = Field(player,"camera") as Camera;
            if (!object.Equals(Field(net,"isHost"),true) || !object.Equals(Field(manager,"IsInNewGame"),true) ||
                !object.Equals(Field(net,"gameManagerStartCalled"),true) ||
                !player || !player.gameObject.activeInHierarchy || !object.Equals(Field(player,"isLocalPlayer"),true) ||
                !raft || !raft.gameObject.activeInHierarchy || !water || !water.gameObject.activeInHierarchy ||
                !cam || !cam.isActiveAndEnabled || cam.targetTexture != null) return "SPAWN";
            if (down >= 5 && (cam != playerCamera || deck != raft || walker != player.transform)) return "SPAWN";
            deck = raft;
            walker = player.transform;
            if (cam != playerCamera) { playerCamera = cam; renders = 0; lastFrame = -1; }
            return renders >= 4 && Time.frameCount-lastFrame <= 2 ? Gameplay(out x,out y) : "CAMERA";
        }

        void Update()
        {
            if (seq >= 1800) { enabled = false; return; }
            var screen = Touchscreen.current;
            if (screen != null) {
                if (screen.primaryTouch.press.wasPressedThisFrame) {
                    down++;
                    if (down == 6) StartWalk();
                    if (down == 5 && look && playerCamera) {
                        yaw = playerCamera.transform.eulerAngles.y;
                        dragStart = renders;
                    }
                }
                if (screen.primaryTouch.press.wasReleasedThisFrame) up++;
            }
            CheckLook();
            CheckWalk();
            if (Time.unscaledTime < next || !Application.isFocused) return;
            next = Time.unscaledTime + 1f;
            int x,y;
            var state = Observe(out x,out y);
            if (state == "LOADING" || state == "SPAWN" || state == "WAIT") {
                move = null; walking = walked = leftInput = false;
                playerCamera = null; renders = 0; lastFrame = -1; look = null; turned = stickMoved = false;
            }
            Debug.Log("RAFT_TRIAL " + token + " " + (++seq) + " " + state + " " + x + " " + y +
                " " + Screen.width + " " + Screen.height + " " + down + " " + up + " " + renders);
        }
    }
}
