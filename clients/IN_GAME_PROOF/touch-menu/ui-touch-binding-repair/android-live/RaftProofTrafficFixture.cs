// Standalone authored Android fixture, never staged in original game.
using System;
using System.Collections.Generic;
using UnityEngine;
using UnityEngine.EventSystems;
using UnityEngine.InputSystem;
using UnityEngine.InputSystem.UI;
using UnityEngine.InputSystem.Users;
using UnityEngine.Rendering;
using UnityEngine.SceneManagement;
using UnityEngine.UI;

namespace RaftIndependentProof
{
    [DefaultExecutionOrder(-11000)]
    public sealed class RaftProofTrafficFixture : MonoBehaviour
    {
        public string runId;
        public GameObject eventHost;
        public Button button;
        public Image feedback;
        InputActionAsset asset;
        InputActionReference pointRef,clickRef;
        InputUser user;
        Touchscreen excluded,fixtureTouch;
        InputAction point,click,keyAction,padAction;
        InputBinding[] oldPoint,oldClick;
        bool scopeReported,proofReported,deviceHook;
        int keyCalls,padCalls;
        EventSystem system;
        InputSystemUIInputModule module;
        RaftProofInputSystemTraffic observer;
        int calls,seq;
        float next;
        bool ready,failed;
        static string B(bool b){return b?"true":"false";}
        void Fail(){if(!failed)Debug.Log("RAFT_TRAFFIC_ANDROID_UNAVAILABLE run="+runId);failed=true;}
        void Awake()
        {
            try
            {
#if !ENABLE_INPUT_SYSTEM
                Fail();return;
#endif
                if(Application.platform!=RuntimePlatform.Android ||
                    SystemInfo.graphicsDeviceType!=GraphicsDeviceType.Vulkan ||
                    !eventHost || eventHost.activeSelf || !button || !feedback ||
                    !System.Text.RegularExpressions.Regex.IsMatch(runId??"","^[0-9]+-[0-9]+$"))
                {Fail();return;}
                system=eventHost.GetComponent<EventSystem>();
                module=eventHost.GetComponent<InputSystemUIInputModule>();
                if(!system || !module || eventHost.GetComponents<BaseInputModule>().Length!=1)
                {Fail();return;}
                asset=ScriptableObject.CreateInstance<InputActionAsset>();
                var map=new InputActionMap("AuthoredUI");asset.AddActionMap(map);
                point=map.AddAction("Point",InputActionType.PassThrough);
                point.expectedControlType="Vector2";
                point.AddBinding("<Mouse>/position",groups:"Fixture");
                point.AddBinding("<Pen>/position",groups:"Fixture");
                click=map.AddAction("Click",InputActionType.PassThrough);
                click.expectedControlType="Button";
                click.AddBinding("<Mouse>/leftButton",groups:"Fixture");
                click.AddBinding("<Pen>/tip",groups:"Fixture");
                oldPoint=new[]{point.bindings[0],point.bindings[1]};
                oldClick=new[]{click.bindings[0],click.bindings[1]};
                var unrelated=new InputActionMap("AuthoredOther");asset.AddActionMap(unrelated);
                keyAction=unrelated.AddAction("Key",InputActionType.Button);
                keyAction.AddBinding("<Keyboard>/space",groups:"Fixture");
                padAction=unrelated.AddAction("Pad",InputActionType.Button);
                padAction.AddBinding("<Gamepad>/buttonSouth",groups:"Fixture");
                asset.AddControlScheme("Fixture").WithOptionalDevice("<Touchscreen>").WithOptionalDevice("<Mouse>")
                    .WithOptionalDevice("<Pen>").WithOptionalDevice("<Keyboard>").WithOptionalDevice("<Gamepad>");
                excluded=InputSystem.AddDevice<Touchscreen>();
                fixtureTouch=InputSystem.AddDevice<Touchscreen>();
                user=InputUser.CreateUserWithoutPairedDevices();
                var devices=new List<InputDevice>();
                foreach(var d in InputSystem.devices)devices.Add(d);
                foreach(var d in devices)Pair(d);
                user.AssociateActionsWithUser(asset);user.ActivateControlScheme("Fixture");
                var mask=asset.bindingMask;
                if(!mask.HasValue||mask.Value.groups!="Fixture"||!String.IsNullOrEmpty(mask.Value.path)||!String.IsNullOrEmpty(mask.Value.action))
                {Fail();return;}
                // Leave both original two-binding actions intact until their UI module is live.
                InputSystem.onDeviceChange+=DeviceChanged;deviceHook=true;
                pointRef=InputActionReference.Create(point);clickRef=InputActionReference.Create(click);
                module.actionsAsset=asset;module.point=pointRef;module.leftClick=clickRef;
                button.onClick.AddListener(Received);
                eventHost.SetActive(true);
                keyAction.performed+=_=>keyCalls++;padAction.performed+=_=>padCalls++;
                keyAction.Enable();padAction.Enable();
            }
            catch(Exception){Fail();}
        }
        bool IsPaired(InputDevice d)
        {
            if(!user.valid)return false;
            foreach(var q in user.pairedDevices)if(ReferenceEquals(q,d))return true;
            return false;
        }
        void Pair(InputDevice d)
        {
            if(d==null||ReferenceEquals(d,excluded)||IsPaired(d))return;
            if(d is Touchscreen||d is Mouse||d is Pen||d is Keyboard||d is Gamepad)
                user=InputUser.PerformPairingWithDevice(d,user);
        }
        void DeviceChanged(InputDevice d,InputDeviceChange change)
        {
            if(change==InputDeviceChange.Added||change==InputDeviceChange.Reconnected)
                try{Pair(d);}catch(Exception){Fail();}
        }
        static bool Same(InputBinding a,InputBinding b)
        {
            return a.id==b.id&&a.name==b.name&&a.path==b.path&&a.action==b.action&&a.groups==b.groups&&
                a.interactions==b.interactions&&a.processors==b.processors&&a.overridePath==b.overridePath&&
                a.overrideInteractions==b.overrideInteractions&&a.overrideProcessors==b.overrideProcessors&&
                a.isComposite==b.isComposite&&a.isPartOfComposite==b.isPartOfComposite;
        }
        bool ScopeValid()
        {
            if(!user.valid||!ReferenceEquals(user.actions,asset)||!user.controlScheme.HasValue||
                user.controlScheme.Value.bindingGroup!="Fixture"||user.hasMissingRequiredDevices||
                !asset.bindingMask.HasValue||asset.bindingMask.Value.groups!="Fixture"||
                !String.IsNullOrEmpty(asset.bindingMask.Value.path)||!String.IsNullOrEmpty(asset.bindingMask.Value.action)||
                point.bindingMask.HasValue||click.bindingMask.HasValue||point.actionMap.bindingMask.HasValue||
                !ReferenceEquals(module.point.action,point)||!ReferenceEquals(module.leftClick.action,click)||
                !point.enabled||!click.enabled||point.bindings.Count!=3||click.bindings.Count!=3||
                !keyAction.enabled||!padAction.enabled||keyAction.bindings.Count!=1||padAction.bindings.Count!=1||
                IsPaired(excluded))return false;
            for(int i=0;i<2;i++)if(!Same(oldPoint[i],point.bindings[i])||!Same(oldClick[i],click.bindings[i]))return false;
            if(point.bindings[2].path!="<Touchscreen>/touch*/position"||click.bindings[2].path!="<Touchscreen>/touch*/press"||
                !asset.bindingMask.Value.Matches(point.bindings[2])||!asset.bindingMask.Value.Matches(click.bindings[2]))return false;
            foreach(var a in new[]{point,click,keyAction,padAction})
                foreach(var c in a.controls)if(!IsPaired(c.device)||ReferenceEquals(c.device,excluded))return false;
            return true;
        }
        void Received()
        {
            calls++;
            feedback.color=Color.green;
        }
        bool Hit()
        {
            var hits=new List<RaycastResult>();
            system.RaycastAll(new PointerEventData(system){position=new Vector2(Screen.width/2f,Screen.height/2f)},hits);
            return hits.Count>0 && hits[0].gameObject==button.gameObject && button.IsInteractable();
        }
        sealed class Totals
        {
            public int rows,raw,handled,point,down,up,other,positive;
            public void Add(RaftProofInputSystemTraffic.Row r)
            {
                if(r==null)return;
                rows++;raw+=r.rawState;handled+=r.rawHandledAtObservation;
                point+=r.pointPerformed;down+=r.clickNonzero;up+=r.clickZero+r.clickCanceled;other+=r.otherControls;
                if(r.rawState>=2 && r.pointPerformed>0 && r.clickNonzero>0 && r.clickZero+r.clickCanceled>0 && r.otherControls==0)positive++;
            }
            public string Format(string p)
            {
                return " "+p+"_rows="+rows+" "+p+"_raw="+raw+" "+p+"_handled="+handled+
                    " "+p+"_point="+point+" "+p+"_down="+down+" "+p+"_up="+up+
                    " "+p+"_other="+other+" "+p+"_positive="+positive;
            }
        }
        void Update()
        {
            if(failed || seq>=120)return;
            try
            {
                if(!ready)
                {
                    if(!Application.isFocused || Screen.width<=0 || Screen.height<=0 ||
                        !RaftProofModuleProcessAudit.CurrentExact(system,module) || !Hit() || calls!=0)return;
                    var m=RaftProofModuleProcessAudit.Describe(module.GetType());
                    if(!m.valid || m.lineage!="OTHER_BASE" || m.moduleOrigin!="OTHER_ASSEMBLY" ||
                        m.processOrigin!="OTHER_ASSEMBLY" || m.declaration!="SELF"){Fail();return;}
                    var result=RaftProofUiTouchRepair.Apply(module);
                    Debug.Log("RAFT_UI_BINDING_LIVE_RESULT run="+runId+" status="+result.status+
                        " applied="+B(result.applied)+" rollback="+B(result.rollbackVerified)+" ui_actions="+result.uiActions+
                        " enabled_actions="+result.enabledActions+" paired_touch="+result.pairedTouchDevices);
                    if(!result.applied){Fail();return;}
                    observer=new RaftProofInputSystemTraffic(system,module);
                    if(!observer.Valid||!ScopeValid()){Fail();return;}
                    scopeReported=true;
                    Debug.Log("RAFT_UI_BINDING_ANDROID_SCOPE run="+runId+" group_preserved=true exact_delta=true user_associated=true unpaired_excluded=true other_actions_unchanged=true live_edit=true");
                    ready=true;
                    Debug.Log("RAFT_TRAFFIC_ANDROID_READY run="+runId+" width="+Screen.width+
                        " height="+Screen.height+" exact_type=true current=true hit=true vulkan=true");
                }
                if(!observer.Valid || !ScopeValid() || !Application.isFocused || SceneManager.GetActiveScene().buildIndex!=0)
                {Fail();return;}
                if(Time.realtimeSinceStartup<next)return;
                next=Time.realtimeSinceStartup+0.5f;seq++;
                var mouse=new Totals();var touch=new Totals();
                foreach(var d in InputSystem.devices)
                {
                    if(d is Mouse)mouse.Add(observer.Snapshot(d));
                    else if(d is Touchscreen)
                    {
                        var row=observer.Snapshot(d);touch.Add(row);
                        if(!proofReported&&scopeReported&&row!=null&&row.rawState>=2&&row.pointPerformed>0&&
                            row.clickNonzero>0&&row.clickZero+row.clickCanceled>0&&row.otherControls==0&&calls==1)
                        {
                            var p=RaftProofPathResolution.Describe(point,d,true);
                            var c=RaftProofPathResolution.Describe(click,d,false);
                            if(!IsPaired(d)||!p.admitted||!c.admitted||p.liveRole<1||c.liveRole<1||
                                !p.findLiveSame||!c.findLiveSame){Fail();return;}
                            proofReported=true;
                            Debug.Log("RAFT_UI_BINDING_ANDROID_PROOF run="+runId+" paired=true point="+p.liveRole+
                                " click="+c.liveRole+" group_preserved=true exact_delta=true actual_button=true unpaired_excluded=true");
                        }
                    }
                }
                Debug.Log("RAFT_TRAFFIC_ANDROID_SAMPLE run="+runId+" seq="+seq+
                    " calls="+calls+" effect="+B(feedback.color==Color.green)+
                    " current="+B(observer.Valid)+mouse.Format("mouse")+touch.Format("touch"));
            }
            catch(Exception){Fail();}
        }
        void OnDestroy()
        {
            if(observer!=null)observer.Dispose();
            if(deviceHook)InputSystem.onDeviceChange-=DeviceChanged;
            if(user.valid)user.UnpairDevicesAndRemoveUser();
            if(excluded!=null&&excluded.added)InputSystem.RemoveDevice(excluded);
            if(fixtureTouch!=null&&fixtureTouch.added)InputSystem.RemoveDevice(fixtureTouch);
            if(pointRef)Destroy(pointRef);if(clickRef)Destroy(clickRef);
            if(asset)Destroy(asset);
        }
    }
}
