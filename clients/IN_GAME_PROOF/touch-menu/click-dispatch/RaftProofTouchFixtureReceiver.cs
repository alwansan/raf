// Authored test receiver only. Never stage in the original project.
using UnityEngine;

public sealed class RaftProofTouchFixtureReceiver : MonoBehaviour
{
    public string runId;
    public Transform expectedArgument;
    public GameObject settingsPanel;
    public bool noEffect;
    public int calls;
    public int wrongArguments;

    public void WithComponent(Transform value)
    {
        calls++;
        bool exact=value && value==expectedArgument;
        if(!exact) wrongArguments++;
        else if(!noEffect) { value.gameObject.SetActive(true); settingsPanel.SetActive(true); } // Authored fixture-only transition.
        Debug.Log("RAFT_TOUCH_FIXTURE_CALL run="+runId+" count="+calls+
            " exact_argument="+(exact?"true":"false")+" fixture_only=true");
    }
}
