// Keep the game's action asset, InputUser and scheme authoritative. The
// temporary Point/Click bindings belong to exactly one active UI module.
using UnityEngine;
using UnityEngine.EventSystems;
using UnityEngine.InputSystem;
using UnityEngine.InputSystem.UI;
using UnityEngine.SceneManagement;

namespace RaftAndroid.TouchInput
{
    [DefaultExecutionOrder(9000)]
    public sealed class AndroidUiTouchHost : MonoBehaviour
    {
        static AndroidUiTouchHost instance;
        AndroidUiTouchBinding binding;
        InputSystemUIInputModule current;
        InputActionAsset owner;
        int scene = -1, attempts;
        float next;
        string lastStatus;

        [RuntimeInitializeOnLoadMethod(RuntimeInitializeLoadType.AfterSceneLoad)]
        static void Boot()
        {
            if (Application.platform != RuntimePlatform.Android || instance) return;
            var root = new GameObject("Raft Android UI binding");
            DontDestroyOnLoad(root);
            instance = root.AddComponent<AndroidUiTouchHost>();
        }

        void Report(string status)
        {
            if (status == lastStatus) return;
            lastStatus = status;
            Debug.Log("RAFT_TOUCH_BINDING scene=" + scene + " state=" + status);
        }

        void Release()
        {
            if (binding == null) return;
            var previous = binding;
            binding = null;
            previous.Dispose();
            if (!previous.rollbackVerified && current && current.isActiveAndEnabled &&
                current.actionsAsset == owner) {
                Report("ROLLBACK_UNVERIFIED");
                enabled = false;
            }
        }

        // A scheme change may temporarily leave the two actions disabled or
        // performing while the cursor moves. Reopen the bounded retry window
        // on a real reconnection without swapping actions in an input callback.
        void DeviceChanged(InputDevice device, InputDeviceChange change)
        {
            if (device.native && (change == InputDeviceChange.Reconnected ||
                change == InputDeviceChange.Added || change == InputDeviceChange.Enabled))
                attempts = 0;
        }
        void OnEnable() { InputSystem.onDeviceChange += DeviceChanged; }
        void OnDisable()
        {
            InputSystem.onDeviceChange -= DeviceChanged;
            Release();
        }

        void LateUpdate()
        {
            if (Time.unscaledTime < next) return;
            next = Time.unscaledTime + 0.25f;
            var es = EventSystem.current;
            var module = es && es.isActiveAndEnabled ? es.currentInputModule as InputSystemUIInputModule : null;
            var asset = module ? module.actionsAsset : null;
            int activeScene = SceneManager.GetActiveScene().handle;
            if (scene != activeScene) {
                scene = activeScene;
                attempts = 0;
                lastStatus = null;
            }
            if (current != module || owner != asset || !module || !module.isActiveAndEnabled) {
                Release();
                current = module;
                owner = asset;
                attempts = 0;
                if (!enabled || !module || !module.isActiveAndEnabled) return;
            }
            if (binding != null) {
                if (binding.applied) return;
                Report(binding.status);
                Release();
                if (!enabled) return;
            }
            if (!owner || !Application.isFocused || attempts >= 8 ||
                Input.touchCount != 0 || Input.GetMouseButton(0) ||
                (Touchscreen.current != null && Touchscreen.current.primaryTouch.press.isPressed)) return;
            if (!module.point || !module.leftClick || module.point.action == null ||
                module.leftClick.action == null || !module.point.action.enabled || !module.leftClick.action.enabled) return;
            if (module.point.action.phase != InputActionPhase.Waiting ||
                module.leftClick.action.phase != InputActionPhase.Waiting) return;
            attempts++;
            binding = AndroidUiTouchBinding.Apply(module);
            if (binding.swapFailure != null && binding.swapFailure != binding.status) Report(binding.swapFailure);
            Report(binding.status);
            if (binding.applied) {
                attempts = 0;
                return;
            }
            if (binding.status == "ROLLBACK_UNVERIFIED") { enabled = false; return; }
            Release();
            next = Time.unscaledTime + Mathf.Min(4f, attempts * 0.5f);
        }
    }
}
