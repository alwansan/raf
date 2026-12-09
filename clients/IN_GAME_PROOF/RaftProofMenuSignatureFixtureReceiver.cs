// Authored fixture only, never installed into original project.
using UnityEngine;
public sealed class RaftProofMenuSignatureFixtureReceiver : MonoBehaviour
{
    public int Calls;
    public void Zero() { Calls++; }
    public void WithInt(int value) { Calls++; }
    public void WithFloat(float value) { Calls++; }
    public void WithString(string value) { Calls++; }
    public void WithBool(bool value) { Calls++; }
    public void Overload() { Calls++; }
    public void Overload(int value) { Calls++; }
}
