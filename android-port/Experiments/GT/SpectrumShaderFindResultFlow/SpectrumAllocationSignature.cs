// Exact typed allocation definition and operand-origin report, separate from
// previous numeric store census. All names are allowlisted Unity API roles.
using Mono.Cecil;

internal static class SpectrumAllocationSignature
{
    internal sealed record Operand(string Type,string Role,string Origin,int? Literal);
    internal sealed record Row(string[] Slots,string Api,string Status,Operand[] Operands);
    private static bool Core(TypeReference t,AssemblyDefinition core)=>t.Scope is AssemblyNameReference a?
        a.FullName==core.Name.FullName:t.Scope is ModuleDefinition m&&m.Assembly==core;
    internal static string TypeKind(TypeReference t,AssemblyDefinition core) {
        if(Core(t,core))return t.FullName switch {
            "UnityEngine.RenderTexture"=>"render_texture",
            "UnityEngine.RenderTextureDescriptor"=>"render_texture_descriptor",
            "UnityEngine.Texture2D"=>"texture_2d",
            "UnityEngine.Texture2DArray"=>"texture_2d_array",
            "UnityEngine.Texture3D"=>"texture_3d",
            "UnityEngine.Cubemap"=>"cubemap",
            "UnityEngine.CubemapArray"=>"cubemap_array",
            "UnityEngine.Texture"=>"texture",
            "UnityEngine.RenderTextureFormat"=>"render_texture_format",
            "UnityEngine.RenderTextureReadWrite"=>"render_texture_read_write",
            "UnityEngine.TextureFormat"=>"texture_format",
            "UnityEngine.Experimental.Rendering.GraphicsFormat"=>"graphics_format",
            "UnityEngine.Experimental.Rendering.TextureCreationFlags"=>"texture_creation_flags",
            _=>"core_other"};
        return t.MetadataType switch {MetadataType.Int32=>"int32",MetadataType.Boolean=>"bool",
            MetadataType.UInt32=>"uint32",MetadataType.Void=>"void",_=>"other"};
    }
    internal static bool Descriptor(TypeReference t,AssemblyDefinition core)=>TypeKind(t,core)=="render_texture_descriptor";
    private static bool Same(TypeReference a,TypeReference b,AssemblyDefinition core) {
        if(a.FullName!=b.FullName||a.MetadataType!=b.MetadataType)return false;
        if(Core(a,core)||Core(b,core))return Core(a,core)&&Core(b,core);
        return a.MetadataType is MetadataType.Int32 or MetadataType.UInt32 or MetadataType.Boolean or MetadataType.Void;
    }
    private static string Role(string? name)=>name switch {
        "width"=>"width","height"=>"height","depth"=>"depth","depthBuffer"=>"depth_buffer",
        "format"=>"format","graphicsFormat"=>"graphics_format","colorFormat"=>"color_format",
        "mipCount"=>"mip_count","mipChain"=>"mip_chain","linear"=>"linear",
        "desc" or "descriptor"=>"descriptor","textureToCopy" or "texture"=>"texture",
        "readWrite"=>"read_write","flags"=>"flags","antiAliasing"=>"anti_aliasing",
        "volumeDepth"=>"volume_depth","size"=>"size",_=>"other"};
    internal static Row Inspect(string[] slots,MethodReference call,string[] origins,int?[] values,AssemblyDefinition core) {
        string kind=TypeKind(call.DeclaringType,core);
        string api=call.Name==".ctor"&&call.HasThis&&call.ReturnType.FullName=="System.Void"?kind+"_constructor":
            call.Name=="GetTemporary"&&!call.HasThis&&kind=="render_texture"?"render_texture_temporary":"other";
        Row Fail(string status)=>new(slots,api,status,Array.Empty<Operand>());
        if(api=="other"||!Core(call.DeclaringType,core)||call.HasGenericParameters||call is GenericInstanceMethod||
           origins.Length!=call.Parameters.Count||values.Length!=origins.Length)return Fail("unresolved");
        var t=core.MainModule.GetType(call.DeclaringType.FullName);
        if(t==null)return Fail("unresolved");
        var ds=t.Methods.Where(d=>d.IsPublic&&d.Name==call.Name&&d.HasThis==call.HasThis&&!d.HasGenericParameters&&
            Same(call.ReturnType,d.ReturnType,core)&&d.Parameters.Count==origins.Length&&
            d.Parameters.Select((p,i)=>Same(call.Parameters[i].ParameterType,p.ParameterType,core)).All(x=>x)).ToArray();
        if(ds.Length!=1)return Fail(ds.Length==0?"unresolved":"ambiguous");
        return new(slots,api,"exact_definition",ds[0].Parameters.Select((p,i)=>new Operand(TypeKind(p.ParameterType,core),Role(p.Name),
            origins[i],values[i] is >=-1 and <=65536?values[i]:null)).ToArray());
    }
    internal static void SelfTest() {
        using var core=AssemblyDefinition.CreateAssembly(new AssemblyNameDefinition("UnityEngine.CoreModule",new Version(1,0,0,0)),"UnityEngine.CoreModule",ModuleKind.Dll);
        var m=core.MainModule;
        TypeDefinition D(string n){var t=new TypeDefinition("UnityEngine",n,TypeAttributes.Public,m.TypeSystem.Object);m.Types.Add(t);return t;}
        var rt=D("RenderTexture");var desc=D("RenderTextureDescriptor");var tx=D("Texture2D");
        MethodDefinition C(TypeDefinition owner,params (string,TypeReference)[] ps){
            var d=new MethodDefinition(".ctor",MethodAttributes.Public|MethodAttributes.SpecialName|MethodAttributes.RTSpecialName,m.TypeSystem.Void);
            foreach(var p in ps)d.Parameters.Add(new ParameterDefinition(p.Item1,ParameterAttributes.None,p.Item2));owner.Methods.Add(d);return d;
        }
        var a=C(rt,("desc",desc));var b=C(rt,("width",m.TypeSystem.Int32),("height",m.TypeSystem.Int32));
        var c=C(tx,("width",m.TypeSystem.Int32),("height",m.TypeSystem.Int32),("mipChain",m.TypeSystem.Boolean));
        Row I(MethodReference x,string[] origins,int?[] values)=>Inspect(new[]{"slot"},x,origins,values,core);
        void Need(bool ok){if(!ok)throw new InvalidOperationException("allocation_signature_control");}
        var r=I(a,new[]{"descriptor_argument"},new int?[]{null});
        Need(r.Api=="render_texture_constructor"&&r.Status=="exact_definition"&&r.Operands.Single()==new Operand("render_texture_descriptor","descriptor","descriptor_argument",null));
        var q=I(b,new[]{"int","numeric_field"},new int?[]{128,null});
        Need(q.Operands[0].Literal==128&&q.Operands[1].Role=="height"&&q.Operands[1].Literal==null);
        Need(I(c,new[]{"int","int","int"},new int?[]{64,64,0}).Api=="texture_2d_constructor");
        Need(I(a,Array.Empty<string>(),Array.Empty<int?>()).Status=="unresolved");
        var fake=new MethodReference(".ctor",m.TypeSystem.Void,new TypeReference("UnityEngine","RenderTexture",m,new AssemblyNameReference("Other",new Version(1,0)))){HasThis=true};
        Need(I(fake,Array.Empty<string>(),Array.Empty<int?>()).Status=="unresolved");
        C(rt,("desc",desc));Need(I(a,new[]{"unknown"},new int?[]{null}).Status=="ambiguous");
        Console.WriteLine("GT_SPECTRUM_ALLOCATION_SIGNATURE_6_CONTROLS_PASS");
    }
}
