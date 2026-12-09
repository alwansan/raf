// Authored test fixture only; never stage in the original player.
using UnityEngine;
public sealed class RaftProofMenuRouteFixtureReceiver : MonoBehaviour
{
    public int Calls;
    public void NewWorld() { Calls++; }
    public void WithValue(int value) { Calls+=value; }
}
