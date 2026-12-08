using UnityEngine;

// Deliberately authored schema, without any original game class or callback.
public sealed class GTConstructorBoundaryWitness : ScriptableObject
{
    public Gradient gradient = new Gradient();
    public AnimationCurve curve = new AnimationCurve();
}
