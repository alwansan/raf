// Authored fixture only; never stage in the authenticated original export.
using UnityEngine;
public sealed class RaftProofMenuObjectFixtureReceiver : MonoBehaviour
{
    public int Calls;
    public void WithGo(GameObject value) { Calls++; }
    public void WithComponent(Transform value) { Calls++; }
    public void Any(UnityEngine.Object value) { Calls++; }
    public void Overload(GameObject value) { Calls++; }
    public void Overload(Transform value) { Calls++; }
}
