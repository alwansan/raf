#!/usr/bin/env python3
"""Add fixed, bounded route outcome logs to the disposable AndroidTouchPointer copy."""
import hashlib,re,sys
from pathlib import Path
PIN="a7ec3b2951c6f6796f2724bab3150bc5a55cef3f"
def blob(s):return hashlib.sha1(("blob "+str(len(s))+"\0").encode()+s).hexdigest()
def instrument(s,run):
    if not re.fullmatch(r"[0-9]+-[0-9]+",run):raise ValueError("run")
    if blob(s.encode())!=PIN:raise ValueError("source_pin")
    def once(a,b):
        nonlocal s
        if s.count(a)!=1:raise ValueError("anchor")
        s=s.replace(a,b,1)
    once("        private void OnEvent(InputEventPtr input, InputDevice device)\n",'''        private static int proofRouteCount;
        private static void ProofRoute(string outcome, string phase)
        {
            // Diagnostics only; never change the input event or routing.
            try
            {
                if(proofRouteCount>=32)return;
                UnityEngine.Debug.Log("RAFT_PROOF_BINDING_ROUTER run='''+run+'''"+" seq="+(++proofRouteCount)+" outcome="+outcome+" phase="+phase);
            }
            catch(System.Exception){}
        }
        private void OnEvent(InputEventPtr input, InputDevice device)
''')
    once("            if (screen == null || input.handled || !input.IsA<StateEvent>()) return;",
         '''            if (screen == null) return;
            if (input.handled) { ProofRoute("ALREADY_HANDLED","UNKNOWN"); return; }
            if (!input.IsA<StateEvent>()) { ProofRoute("NON_STATE","UNKNOWN"); return; }''')
    once("                if (id == 0) return; // Unity touch IDs must be non-zero.",
         '                if (id == 0) { ProofRoute("ZERO_ID","UNKNOWN"); return; } // Unity touch IDs must be non-zero.')
    once("                    !screen.primaryTouch.phase.ReadValueFromEvent(input, out phase)) return;",
         '                    !screen.primaryTouch.phase.ReadValueFromEvent(input, out phase)) { ProofRoute("DECODE_UNAVAILABLE","UNKNOWN"); return; }')
    once("            if (suspended) { input.handled = true; return; }",
         '''            string proofPhase=phase==TouchPhase.Began?"BEGAN":phase==TouchPhase.Ended?"ENDED":phase==TouchPhase.Canceled?"CANCELED":
                phase==TouchPhase.Moved?"MOVED":phase==TouchPhase.Stationary?"STATIONARY":"OTHER";
            if (suspended) { input.handled = true; ProofRoute("SUSPENDED",proofPhase); return; }''')
    once("                return; // sticky ownership preserves controller/editor drags",
         '                ProofRoute("UI_PRESERVED",proofPhase);\n                return; // sticky ownership preserves controller/editor drags')
    once("            input.handled = true;\n            if (phase == TouchPhase.Began)",
         '            input.handled = true;\n            ProofRoute("GAMEPLAY_CONSUMED",proofPhase);\n            if (phase == TouchPhase.Began)')
    return s
def main():
    source,target,run=sys.argv[1:]
    raw=Path(source).read_bytes()
    if blob(raw)!=PIN or Path(target).read_bytes()!=raw:raise ValueError("copy_identity")
    result=instrument(raw.decode("utf-8"),run)
    # The diagnostic file is the exact staged build copy, never repository source.
    Path(target).write_bytes(result.encode("utf-8"))
    print("RAFT_BINDING_ROUTER_STAGE exact_source=true diagnostic_copy=true routing_mutation=false")
if __name__=="__main__":main()
