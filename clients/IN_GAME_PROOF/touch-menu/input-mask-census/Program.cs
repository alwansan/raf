using System;
using System.IO;
using System.Linq;
using System.Collections.Generic;
using System.Reflection;
using System.Reflection.Emit;
using System.Reflection.Metadata;
using System.Reflection.Metadata.Ecma335;
using System.Reflection.PortableExecutable;
using System.Security.Cryptography;
using System.Text.Json;

// Static IL census, no original DLL execution, no game names or IL exported.
static class Program
{
    const string Package="Unity.InputSystem";
    const string Ns="UnityEngine.InputSystem";
    const string OriginalSha="0a6f0527856a9ce538d8d4217358b467c58fdcfad95e0ebebf9588c48f24f72e";
    static readonly Dictionary<ushort,OpCode> Ops=typeof(OpCodes).GetFields(BindingFlags.Public|BindingFlags.Static)
        .Where(f=>f.FieldType==typeof(OpCode)).Select(f=>(OpCode)f.GetValue(null)!)
        .GroupBy(o=>unchecked((ushort)o.Value)).ToDictionary(g=>g.Key,g=>g.First());
    static readonly string[] Keys={"asset_mask_set","map_mask_set","action_mask_set","asset_mask_get","map_mask_get","action_mask_get",
        "asset_devices_set","map_devices_set","collection_mask_set","collection_mask_get","collection_devices_set","mask_factory","player_scheme_switch","player_scheme_auto_switch_set",
        "player_actions_set","input_user_scheme_activate","input_user_actions_associate","input_user_pair_device",
        "ui_asset_set","ui_point_set","ui_click_set","binding_override","binding_enable_disable"};
    static void Need(bool b){if(!b)throw new InvalidDataException();}
    static string? Category(string owner,string name)
    {
        return (owner,name) switch
        {
            (Ns+".InputActionAsset","set_bindingMask")=>"asset_mask_set",
            (Ns+".InputActionMap","set_bindingMask")=>"map_mask_set",
            (Ns+".InputAction","set_bindingMask")=>"action_mask_set",
            (Ns+".InputActionAsset","get_bindingMask")=>"asset_mask_get",
            (Ns+".InputActionMap","get_bindingMask")=>"map_mask_get",
            (Ns+".InputAction","get_bindingMask")=>"action_mask_get",
            (Ns+".InputActionAsset","set_devices")=>"asset_devices_set",
            (Ns+".InputActionMap","set_devices")=>"map_devices_set",
            (Ns+".IInputActionCollection" or Ns+".IInputActionCollection2","set_bindingMask")=>"collection_mask_set",
            (Ns+".IInputActionCollection" or Ns+".IInputActionCollection2","get_bindingMask")=>"collection_mask_get",
            (Ns+".IInputActionCollection" or Ns+".IInputActionCollection2","set_devices")=>"collection_devices_set",
            (Ns+".InputBinding","MaskByGroup" or "MaskByGroups" or "MaskByAction" or "MaskByPath")=>"mask_factory",
            (Ns+".PlayerInput","SwitchCurrentControlScheme")=>"player_scheme_switch",
            (Ns+".PlayerInput","set_neverAutoSwitchControlSchemes" or "set_defaultControlScheme")=>"player_scheme_auto_switch_set",
            (Ns+".PlayerInput","set_actions")=>"player_actions_set",
            (Ns+".Users.InputUser","ActivateControlScheme")=>"input_user_scheme_activate",
            (Ns+".Users.InputUser","AssociateActionsWithUser")=>"input_user_actions_associate",
            (Ns+".Users.InputUser","PerformPairingWithDevice")=>"input_user_pair_device",
            (Ns+".UI.InputSystemUIInputModule","set_actionsAsset")=>"ui_asset_set",
            (Ns+".UI.InputSystemUIInputModule","set_point")=>"ui_point_set",
            (Ns+".UI.InputSystemUIInputModule","set_leftClick")=>"ui_click_set",
            (Ns+".InputActionRebindingExtensions","ApplyBindingOverride" or "ApplyBindingOverrides" or "LoadBindingOverridesFromJson" or "RemoveBindingOverride" or "RemoveAllBindingOverrides")=>"binding_override",
            (Ns+".InputAction" or Ns+".InputActionMap" or Ns+".InputActionAsset","Enable" or "Disable")=>"binding_enable_disable",
            _=>null
        };
    }
    static string Provider(string owner)=>owner switch
    {
        Ns+".PlayerInput"=>"PLAYER_INPUT",
        Ns+".Users.InputUser"=>"INPUT_USER",
        Ns+".InputActionAsset"=>"ACTION_ASSET",
        Ns+".InputActionMap"=>"ACTION_MAP",
        Ns+".InputAction"=>"ACTION",
        Ns+".UI.InputSystemUIInputModule"=>"UI_MODULE",
        _=>"OTHER"
    };
    static (string owner,string assembly) Type(MetadataReader r,EntityHandle h,string self)
    {
        if(h.Kind==HandleKind.TypeDefinition)
        {
            var d=r.GetTypeDefinition((TypeDefinitionHandle)h);
            return (r.GetString(d.Namespace)+"."+r.GetString(d.Name),self);
        }
        if(h.Kind==HandleKind.TypeReference)
        {
            var d=r.GetTypeReference((TypeReferenceHandle)h);
            var a=d.ResolutionScope;
            string scope=a.Kind==HandleKind.AssemblyReference?r.GetString(r.GetAssemblyReference((AssemblyReferenceHandle)a).Name):"";
            return (r.GetString(d.Namespace)+"."+r.GetString(d.Name),scope);
        }
        return ("","");
    }
    static (string owner,string assembly,string name) Member(MetadataReader r,EntityHandle h,string self)
    {
        if(h.Kind==HandleKind.MethodSpecification)h=r.GetMethodSpecification((MethodSpecificationHandle)h).Method;
        if(h.Kind==HandleKind.MemberReference)
        {
            var d=r.GetMemberReference((MemberReferenceHandle)h);
            var t=Type(r,d.Parent,self);
            return (t.owner,t.assembly,r.GetString(d.Name));
        }
        if(h.Kind==HandleKind.MethodDefinition)
        {
            var d=r.GetMethodDefinition((MethodDefinitionHandle)h);
            var t=Type(r,d.GetDeclaringType(),self);
            return (t.owner,t.assembly,r.GetString(d.Name));
        }
        return ("","","");
    }
    static int ReadI(byte[] b,int p){Need(p>=0&&p<=b.Length-4);return BitConverter.ToInt32(b,p);}
    static IEnumerable<EntityHandle> CallTokens(byte[] b)
    {
        Need(b.Length<=2097152);
        int p=0;
        while(p<b.Length)
        {
            ushort code=b[p++];
            if(code==0xfe){Need(p<b.Length);code=(ushort)(0xfe00|b[p++]);}
            Need(Ops.ContainsKey(code));var op=Ops[code];int n;
            switch(op.OperandType)
            {
                case OperandType.InlineNone:n=0;break;
                case OperandType.ShortInlineBrTarget:case OperandType.ShortInlineI:case OperandType.ShortInlineVar:n=1;break;
                case OperandType.InlineVar:n=2;break;
                case OperandType.InlineI8:case OperandType.InlineR:n=8;break;
                case OperandType.InlineSwitch:
                    int count=ReadI(b,p);Need(count>=0&&count<=(b.Length-p-4)/4);n=4+4*count;break;
                case OperandType.InlineMethod:
                    if(op==OpCodes.Call||op==OpCodes.Callvirt||op==OpCodes.Newobj||op==OpCodes.Ldftn||op==OpCodes.Ldvirtftn||op==OpCodes.Jmp)
                        yield return MetadataTokens.EntityHandle(ReadI(b,p));
                    n=4;break;
                case OperandType.InlineBrTarget:case OperandType.InlineField:case OperandType.InlineI:
                case OperandType.InlineSig:case OperandType.InlineString:case OperandType.InlineTok:
                case OperandType.InlineType:case OperandType.ShortInlineR:n=4;break;
                default:throw new InvalidDataException();
            }
            Need(n>=0&&n<=b.Length-p);p+=n;
        }
    }
    sealed class Result
    {
        public int method_definitions {get;set;}
        public int method_bodies {get;set;}
        public int method_reference_instructions {get;set;}
        public int input_system_exact_owner_references {get;set;}
        public int unresolved_member_references {get;set;}
        public int methods_with_asset_mask_and_scheme_reference {get;set;}
        public int methods_with_asset_mask_and_mask_factory {get;set;}
        public int methods_with_collection_mask_and_mask_factory {get;set;}
        public Dictionary<string,int> sites {get;set;}=Keys.ToDictionary(k=>k,k=>0);
        public Dictionary<string,int> methods {get;set;}=Keys.ToDictionary(k=>k,k=>0);
        public Dictionary<string,int> collection_mask_writer_method_provider {get;set;}=
            new[]{"PLAYER_INPUT","INPUT_USER","ACTION_ASSET","ACTION_MAP","ACTION","UI_MODULE","OTHER"}.ToDictionary(k=>k,k=>0);
        public Dictionary<string,int> asset_mask_writer_method_provider {get;set;}=
            new[]{"PLAYER_INPUT","INPUT_USER","ACTION_ASSET","ACTION_MAP","ACTION","UI_MODULE","OTHER"}.ToDictionary(k=>k,k=>0);
    }
    static Result Scan(string path,string expected,bool fixture=false)
    {
        var fi=new FileInfo(path);Need(fi.Exists&&fi.Length>0&&fi.Length<=64000000&&!fi.Attributes.HasFlag(FileAttributes.ReparsePoint));
        using var fs=File.OpenRead(path);using var pe=new PEReader(fs);Need(pe.HasMetadata);
        var r=pe.GetMetadataReader();Need(r.IsAssembly);
        string self=r.GetString(r.GetAssemblyDefinition().Name);
        Need(self==expected);var q=new Result();q.method_definitions=r.MethodDefinitions.Count;
        Need(q.method_definitions>0&&q.method_definitions<=150000);
        foreach(var h in r.MethodDefinitions)
        {
            var d=r.GetMethodDefinition(h);
            if(d.RelativeVirtualAddress==0)continue;
            q.method_bodies++;
            var body=pe.GetMethodBody(d.RelativeVirtualAddress).GetILBytes();Need(body!=null);
            var seen=new HashSet<string>();
            foreach(var token in CallTokens(body!))
            {
                Need(++q.method_reference_instructions<=5000000);
                var m=Member(r,token,self);
                if(m.owner.Length==0){q.unresolved_member_references++;continue;}
                if(m.assembly!=Package&&!(fixture&&m.assembly==self))continue;
                if(!m.owner.StartsWith(Ns+".",StringComparison.Ordinal))continue;
                q.input_system_exact_owner_references++;
                var cat=Category(m.owner,m.name);if(cat==null)continue;
                q.sites[cat]++;seen.Add(cat);
            }
            foreach(var k in seen)q.methods[k]++;
            if(seen.Contains("collection_mask_set"))
            {
                var own=Type(r,d.GetDeclaringType(),self);
                q.collection_mask_writer_method_provider[Provider(own.owner)]++;
                if(seen.Contains("mask_factory"))q.methods_with_collection_mask_and_mask_factory++;
            }
            if(seen.Contains("asset_mask_set"))
            {
                var own=Type(r,d.GetDeclaringType(),self);
                q.asset_mask_writer_method_provider[Provider(own.owner)]++;
                if(seen.Contains("player_scheme_switch")||seen.Contains("input_user_scheme_activate"))q.methods_with_asset_mask_and_scheme_reference++;
                if(seen.Contains("mask_factory"))q.methods_with_asset_mask_and_mask_factory++;
            }
        }
        Need(q.method_bodies>0);
        return q;
    }
    static void SelfTest()
    {
        var self=typeof(Program).Assembly;
        var q=Scan(self.Location,self.GetName().Name!,true);
        foreach(var k in new[]{"asset_mask_set","asset_mask_get","map_mask_set","action_mask_set","mask_factory","player_scheme_switch","input_user_scheme_activate","ui_asset_set","ui_point_set","ui_click_set","collection_mask_set","collection_mask_get","collection_devices_set"})
            Need(q.sites[k]==1&&q.methods[k]==1);
        Need(q.methods_with_asset_mask_and_scheme_reference==1&&q.methods_with_asset_mask_and_mask_factory==1&&q.asset_mask_writer_method_provider["OTHER"]==1&&q.collection_mask_writer_method_provider["OTHER"]==1&&q.methods_with_collection_mask_and_mask_factory==1);
        Need(Category("Other.InputActionAsset","set_bindingMask")==null);
        Need(!CallTokens(new byte[]{0x00,0x2a}).Any());
        bool refused=false;try{CallTokens(new byte[]{0xfe}).ToList();}catch(InvalidDataException){refused=true;}Need(refused);
        Console.WriteLine("RAFT_MASK_CENSUS_SELF_TEST passed=true authored_fixture_only=true");
    }
    static int Main(string[] args)
    {
        try
        {
            if(args.SequenceEqual(new[]{"--self-test"})){SelfTest();return 0;}
            Need(args.Length==3);
            string run=args[0];Need(System.Text.RegularExpressions.Regex.IsMatch(run,@"^\d+-\d+$"));
            string original=args[1],package=args[2];
            Need(new FileInfo(original).Length==3211776);
            using(var f=File.OpenRead(original))Need(Convert.ToHexString(SHA256.HashData(f)).ToLowerInvariant()==OriginalSha);
            var game=Scan(original,"Assembly-CSharp");
            Result? input=null;
            if(File.Exists(package))input=Scan(package,Package);
            var report=new{run_id=run,status="AUTHENTIC_ORIGINAL_STATIC_IL_CENSUS",original_sha_verified=true,
                original_game_assembly=game,original_input_system_provider_present=input!=null,original_input_system_provider=input,
                static_method_references_only=true,method_reference_not_execution=true,all_indirect_routes_resolved=false,
                live_mask_writer_verified=false,original_mask_causality_confirmed=false,original_menu_repair_verified=false,
                white_mesh_repair_verified=false,original_identifiers_or_code_exported=false,original_dll_executed=false};
            Console.WriteLine("RAFT_MASK_WRITER_CENSUS "+JsonSerializer.Serialize(report));return 0;
        }
        catch(Exception){Console.WriteLine("RAFT_MASK_CENSUS_UNAVAILABLE safe_failure=true");return 2;}
    }
}
// Authored controls only, not Unity package source.
static class AuthoredFixture
{
    public static void Sites(UnityEngine.InputSystem.InputActionAsset a,UnityEngine.InputSystem.InputActionMap m,UnityEngine.InputSystem.InputAction x,
        UnityEngine.InputSystem.PlayerInput p,UnityEngine.InputSystem.Users.InputUser u,UnityEngine.InputSystem.UI.InputSystemUIInputModule ui,UnityEngine.InputSystem.IInputActionCollection col)
    {
        a.bindingMask=UnityEngine.InputSystem.InputBinding.MaskByGroup("test");
        _=a.bindingMask;col.bindingMask=1;_=col.bindingMask;col.devices=1;
        m.bindingMask=1;x.bindingMask=1;p.SwitchCurrentControlScheme("test");u.ActivateControlScheme("test");
        ui.actionsAsset=a;ui.point=x;ui.leftClick=x;
        _=new Other.InputActionAsset(); // unrelated type must not be counted
    }
}
namespace UnityEngine.InputSystem
{
    interface IInputActionCollection {int bindingMask{get;set;} int devices{get;set;}}
    class InputActionAsset {public int bindingMask{get;set;}}
    class InputActionMap {public int bindingMask{get;set;}}
    class InputAction {public int bindingMask{get;set;}}
    static class InputBinding {public static int MaskByGroup(string s)=>s.Length;}
    class PlayerInput {public void SwitchCurrentControlScheme(string s){}}
    namespace Users {class InputUser {public void ActivateControlScheme(string s){}}}
    namespace UI {class InputSystemUIInputModule {public InputActionAsset? actionsAsset{get;set;} public InputAction? point{get;set;} public InputAction? leftClick{get;set;}}}
}
namespace Other {class InputActionAsset {public int bindingMask{get;set;}}}
