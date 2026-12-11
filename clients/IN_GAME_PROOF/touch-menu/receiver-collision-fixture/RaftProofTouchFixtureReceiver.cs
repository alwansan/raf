// Authored test receiver only. Never stage in the original project.
using UnityEngine;

public sealed class RaftProofTouchFixtureReceiver : MonoBehaviour
{
    public string runId;
    public Transform expectedArgument;
    public GameObject settingsPanel;
    public bool noEffect;
    public bool decoy;
    // Authored negative identity control only. Never staged in the original
    // project. Same instrumented method on a separate receiver before input.
    void Start()
    {
        if(decoy) WithComponent(expectedArgument);
    }
    // Deliberate same Cecil FullName with different generic arity.
    // Bodies differ, so dropping or conflating either must fail preservation.
    static int ArityControl<T>() { return 17; }
    static int ArityControl<T,U>() { return 29; }
    public int calls;
    public int wrongArguments;

    public void WithComponent(Transform value)
    {
        if(decoy)
        {
            Debug.Log("RAFT_RECEIVER_DECOY run="+runId+" fixture_only=true");
            return;
        }
        calls++;
        bool exact=value && value==expectedArgument;
        if(!exact) wrongArguments++;
        else if(!noEffect) { value.gameObject.SetActive(true); settingsPanel.SetActive(true); } // Authored fixture-only transition.
        Debug.Log("RAFT_TOUCH_FIXTURE_CALL run="+runId+" count="+calls+
            " exact_argument="+(exact?"true":"false")+" fixture_only=true");
    }
}
