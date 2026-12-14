// Authored editor fixture, no game resources. Cross-check public paths and
// inherited Pointer controls independently, not a live repair or event test.
using System;
using UnityEditor;
using UnityEngine;
using UnityEngine.InputSystem;
using UnityEngine.InputSystem.UI;

namespace RaftIndependentProof
{
    public static class RaftProofBuildEntry
    {
        static void Need(bool b){if(!b)throw new InvalidOperationException("path family control");}
        static string B(bool b)=>b?"true":"false";
        static void Observe(string run,string label,string family,string path,Touchscreen exact,bool point,int positive)
        {
            var q=RaftProofPathFamilies.Describe(path,exact,point);
            Debug.Log("RAFT_PATH_FAMILY_ROW run="+run+" case="+label+" action="+(point?"POINT":"CLICK")+
                " family="+q.family+" status="+q.status+" admitted="+B(q.admitted)+" parity="+B(q.matchFindParity)+
                " narrow="+q.narrow+" top="+q.top+" expected="+q.expected+" match_narrow="+q.matchedNarrow+
                " match_wide="+q.matchedWide+" find_exact="+q.foundExactDevice+" find_narrow="+q.foundNarrow+
                " find_wide="+q.foundWide+" find_other_exact="+q.foundOtherExact+" find_other_devices="+q.foundOtherDevices);
            Need(q.family==family&&q.status=="OBSERVED"&&q.admitted&&q.narrow>0&&q.expected==q.narrow+q.top&&
                q.foundExactDevice==q.foundWide+q.foundOtherExact&&q.matchedWide<=q.expected&&q.foundWide<=q.expected);
            if(positive==1)Need(q.foundWide>0&&q.matchedWide>0);
            if(positive==0)Need(q.foundWide==0&&q.matchedWide==0);
        }
        public static void Build()
        {
            var run=Environment.GetEnvironmentVariable("RAFT_INDEPENDENT_PROOF_RUN");
            Need(!String.IsNullOrEmpty(run)&&Application.isBatchMode&&Application.unityVersion=="2021.3.45f2"&&EditorUserBuildSettings.activeBuildTarget==BuildTarget.Android);
            Debug.Log("RAFT_PROOF_CHECKPOINT_ENTRY run="+run);
            var pkg=UnityEditor.PackageManager.PackageInfo.FindForAssembly(typeof(InputSystemUIInputModule).Assembly);
            Need(pkg!=null&&pkg.name=="com.unity.inputsystem"&&pkg.version=="1.7.0");
            Debug.Log("RAFT_PATH_FAMILY_PACKAGE run="+run+" exact_package=true");
            Touchscreen touch=null,other=null;Mouse mouse=null;Gamepad gamepad=null;Keyboard keyboard=null;
            try
            {
                touch=InputSystem.AddDevice<Touchscreen>();other=InputSystem.AddDevice<Touchscreen>();
                mouse=InputSystem.AddDevice<Mouse>();gamepad=InputSystem.AddDevice<Gamepad>();keyboard=InputSystem.AddDevice<Keyboard>();
                foreach(bool point in new[]{true,false})
                {
                    string w=point?"position":"press";
                    Observe(run,"PRIMARY","TOUCH_PRIMARY","<Touchscreen>/primaryTouch/"+w,touch,point,1);
                    Observe(run,"WILDCARD","TOUCH_WILDCARD","<Touchscreen>/touch*/"+w,touch,point,1);
                    Observe(run,"TOP","TOUCH_TOP_LEVEL","<Touchscreen>/"+w,touch,point,-1);
                    Observe(run,"POINTER","POINTER_TOP_LEVEL","<Pointer>/"+w,touch,point,-1);
                    Observe(run,"MOUSE","MOUSE","<Mouse>/"+(point?"position":"leftButton"),touch,point,0);
                    Observe(run,"GAMEPAD","GAMEPAD","<Gamepad>/"+(point?"leftStick":"buttonSouth"),touch,point,0);
                    Observe(run,"KEYBOARD","KEYBOARD","<Keyboard>/"+(point?"w":"space"),touch,point,0);
                    Observe(run,"OTHER_TOUCH_CONTROL","TOUCH_OTHER","<Touchscreen>/primaryTouch/"+(point?"delta":"tap"),touch,point,0);
                    Observe(run,"OTHER_POINTER_CONTROL","POINTER_OTHER","<Pointer>/delta",touch,point,0);
                }
            }
            finally
            {
                foreach(var d in new InputDevice[]{touch,other,mouse,gamepad,keyboard})if(d!=null&&d.added)InputSystem.RemoveDevice(d);
            }
            Debug.Log("RAFT_PATH_FAMILY_COMPLETE run="+run+" rows=18 authored_devices=true read_only_helper=true original_game=false");
            EditorApplication.Exit(0);
        }
    }
}
