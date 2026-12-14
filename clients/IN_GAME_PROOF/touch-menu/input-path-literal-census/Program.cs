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

// Static embedded input-action JSON census; no original execution or strings exported.
static class Program
{
    const string Package="Unity.InputSystem";
    const string Ns="UnityEngine.InputSystem";
    const string OriginalSha="0a6f0527856a9ce538d8d4217358b467c58fdcfad95e0ebebf9588c48f24f72e";
    static readonly Dictionary<ushort,OpCode> Ops=typeof(OpCodes).GetFields(BindingFlags.Public|BindingFlags.Static)
        .Where(f=>f.FieldType==typeof(OpCode)).Select(f=>(OpCode)f.GetValue(null)!)
        .GroupBy(o=>unchecked((ushort)o.Value)).ToDictionary(g=>g.Key,g=>g.First());

    static int ReadI(byte[] b,int p){Need(p>=0&&p<=b.Length-4);return BitConverter.ToInt32(b,p);}
    static IEnumerable<UserStringHandle> StringTokens(byte[] b)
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
                    n=4;break;
                case OperandType.InlineString:
                    int token=ReadI(b,p);Need((token&unchecked((int)0xff000000))==0x70000000);
                    yield return MetadataTokens.UserStringHandle(token&0x00ffffff);n=4;break;
                case OperandType.InlineBrTarget:case OperandType.InlineField:case OperandType.InlineI:
                case OperandType.InlineSig:case OperandType.InlineTok:
                case OperandType.InlineType:case OperandType.ShortInlineR:n=4;break;
                default:throw new InvalidDataException();
            }
            Need(n>=0&&n<=b.Length-p);p+=n;
        }
    }
    static void Need(bool b){if(!b)throw new InvalidDataException();}
    static readonly string[] Categories={"TOUCH_PRIMARY","TOUCH_WILDCARD","TOUCH_TOP_LEVEL","TOUCH_OTHER","POINTER_TOP_LEVEL","POINTER_OTHER","MOUSE","PEN","GAMEPAD","KEYBOARD","OTHER_LAYOUT","OTHER_PATH","EMPTY"};
    static string Str(JsonElement x,string k)=>x.TryGetProperty(k,out var v)&&v.ValueKind==JsonValueKind.String?v.GetString()??"":"";
    static bool Eq(string a,string b)=>string.Equals(a,b,StringComparison.OrdinalIgnoreCase);
    static string Category(string p,bool point)
    {
        if(p.Length==0)return "EMPTY";
        string v=p.ToLowerInvariant();string wanted=point?"position":"press";
        if(v.StartsWith("<touchscreen>"))
        {
            var tail=v.Substring("<touchscreen>".Length);
            if(tail=="/primarytouch/"+wanted)return "TOUCH_PRIMARY";
            if(tail=="/touch*/"+wanted)return "TOUCH_WILDCARD";
            if(tail=="/"+wanted)return "TOUCH_TOP_LEVEL";
            return "TOUCH_OTHER";
        }
        if(v.StartsWith("<pointer>"))return v=="<pointer>/"+wanted?"POINTER_TOP_LEVEL":"POINTER_OTHER";
        if(v.StartsWith("<mouse>"))return "MOUSE";
        if(v.StartsWith("<pen>"))return "PEN";
        if(v.StartsWith("<gamepad>"))return "GAMEPAD";
        if(v.StartsWith("<keyboard>"))return "KEYBOARD";
        return v.StartsWith("<")?"OTHER_LAYOUT":"OTHER_PATH";
    }
    sealed class Role
    {
        public int actions{get;set;}
        public int bindings{get;set;}
        public int group_bearing{get;set;}
        public int composite_or_part{get;set;}
        public Dictionary<string,int> path_categories{get;set;}=Categories.ToDictionary(k=>k,k=>0);
    }
    sealed class Result
    {
        public int method_bodies{get;set;}
        public int string_instructions{get;set;}
        public int distinct_string_handles{get;set;}
        public int json_shape_candidates{get;set;}
        public int input_action_json_literals{get;set;}
        public int maps{get;set;}
        public int conventional_point_click_maps{get;set;}
        public int conventional_pair_maps_with_two_bindings_each{get;set;}
        public int pair_maps_with_zero_lexical_touch_or_pointer_paths{get;set;}
        public int pair_maps_with_any_lexical_touch_or_pointer_paths{get;set;}
        public Role point{get;set;}=new Role();
        public Role click{get;set;}=new Role();
    }
    static bool True(JsonElement x,string k)=>x.TryGetProperty(k,out var v)&&v.ValueKind==JsonValueKind.True;
    static bool Array(JsonElement x,string k,out JsonElement a){a=default;return x.ValueKind==JsonValueKind.Object&&x.TryGetProperty(k,out a)&&a.ValueKind==JsonValueKind.Array;}
    static bool IsPoint(string n)=>Eq(n,"Point");
    static bool IsClick(string n)=>Eq(n,"Click")||Eq(n,"LeftClick")||Eq(n,"Left Click");
    static bool Touchish(string cat)=>cat.StartsWith("TOUCH_",StringComparison.Ordinal)||cat.StartsWith("POINTER_",StringComparison.Ordinal);
    static void Analyze(string s,Result q)
    {
        Need(s.Length<=4000000);
        if(!s.TrimStart().StartsWith("{",StringComparison.Ordinal)||!s.Contains("\"maps\"",StringComparison.Ordinal))return;
        q.json_shape_candidates++;
        JsonDocument d;
        try{d=JsonDocument.Parse(s,new JsonDocumentOptions{MaxDepth=64});}
        catch(JsonException){return;}
        using(d)
        {
            if(!Array(d.RootElement,"maps",out var maps))return;
            Need(maps.GetArrayLength()<=256);
            // Admit standard maps only. Do not export original JSON.
            foreach(var map in maps.EnumerateArray())
                if(!Array(map,"actions",out var acts)||!Array(map,"bindings",out var binds)||
                    acts.GetArrayLength()>1024||binds.GetArrayLength()>8192||
                    acts.EnumerateArray().Any(x=>x.ValueKind!=JsonValueKind.Object)||
                    binds.EnumerateArray().Any(x=>x.ValueKind!=JsonValueKind.Object))return;
            q.input_action_json_literals++;
            foreach(var map in maps.EnumerateArray())
            {
                q.maps++;
                var acts=map.GetProperty("actions").EnumerateArray().ToArray();
                var binds=map.GetProperty("bindings").EnumerateArray().ToArray();
                var ps=acts.Where(x=>IsPoint(Str(x,"name"))).ToArray();
                var cs=acts.Where(x=>IsClick(Str(x,"name"))).ToArray();
                if(ps.Length!=1||cs.Length!=1)continue;
                q.conventional_point_click_maps++;
                bool Match(JsonElement x,JsonElement a)
                {
                    string r=Str(x,"action"),id=Str(a,"id");
                    return r.Length>0&&(Eq(r,Str(a,"name"))||(id.Length>0&&Eq(r,id)));
                }
                var pb=binds.Where(x=>Match(x,ps[0])).ToArray();
                var cb=binds.Where(x=>Match(x,cs[0])).ToArray();
                if(pb.Length==2&&cb.Length==2)q.conventional_pair_maps_with_two_bindings_each++;
                bool touchish=false;
                foreach(var side in new[]{(role:q.point,bindings:pb,point:true),(role:q.click,bindings:cb,point:false)})
                {
                    side.role.actions++;
                    foreach(var b in side.bindings)
                    {
                        var p=Str(b,"path");Need(p.Length<=4096);
                        string cat=Category(p,side.point);
                        side.role.bindings++;side.role.path_categories[cat]++;
                        if(Str(b,"groups").Length>0)side.role.group_bearing++;
                        if(True(b,"isComposite")||True(b,"isPartOfComposite"))side.role.composite_or_part++;
                        if(Touchish(cat))touchish=true;
                    }
                }
                if(touchish)q.pair_maps_with_any_lexical_touch_or_pointer_paths++;
                else q.pair_maps_with_zero_lexical_touch_or_pointer_paths++;
            }
        }
    }
    static Result Scan(string path,string expected)
    {
        var fi=new FileInfo(path);Need(fi.Exists&&fi.Length>0&&fi.Length<=64000000&&!fi.Attributes.HasFlag(FileAttributes.ReparsePoint));
        using var fs=File.OpenRead(path);using var pe=new PEReader(fs);Need(pe.HasMetadata);
        var r=pe.GetMetadataReader();Need(r.IsAssembly&&r.GetString(r.GetAssemblyDefinition().Name)==expected);
        var q=new Result();var seen=new HashSet<UserStringHandle>();
        Need(r.MethodDefinitions.Count>0&&r.MethodDefinitions.Count<=150000);
        long stringChars=0;
        foreach(var h in r.MethodDefinitions)
        {
            var m=r.GetMethodDefinition(h);if(m.RelativeVirtualAddress==0)continue;
            q.method_bodies++;
            var body=pe.GetMethodBody(m.RelativeVirtualAddress).GetILBytes();Need(body!=null);
            foreach(var hstr in StringTokens(body!))
            {
                Need(++q.string_instructions<=5000000);
                if(!seen.Add(hstr))continue;
                Need(seen.Count<=100000);
                string value=r.GetUserString(hstr);
                stringChars+=value.Length;Need(stringChars<=64000000);
                Analyze(value,q);
            }
        }
        q.distinct_string_handles=seen.Count;Need(q.method_bodies>0);
        return q;
    }
    static string AuthoredLiteral()=>"{\"maps\":[{\"name\":\"Authored\",\"actions\":[{\"name\":\"Point\",\"id\":\"p\"},{\"name\":\"LeftClick\",\"id\":\"c\"}],\"bindings\":[{\"action\":\"p\",\"path\":\"<Pointer>/position\",\"groups\":\"A\"},{\"action\":\"Point\",\"path\":\"<Touchscreen>/touch*/position\"},{\"action\":\"c\",\"path\":\"<Mouse>/leftButton\",\"groups\":\"A\"},{\"action\":\"LeftClick\",\"path\":\"<Touchscreen>/primaryTouch/press\"}]}]}";
    static void SelfTest()
    {
        var a=new Result();Analyze(AuthoredLiteral(),a);
        Need(a.input_action_json_literals==1&&a.conventional_pair_maps_with_two_bindings_each==1&&a.pair_maps_with_any_lexical_touch_or_pointer_paths==1);
        Need(a.point.path_categories["POINTER_TOP_LEVEL"]==1&&a.point.path_categories["TOUCH_WILDCARD"]==1&&a.click.path_categories["MOUSE"]==1&&a.click.path_categories["TOUCH_PRIMARY"]==1);
        var self=typeof(Program).Assembly;
        var q=Scan(self.Location,self.GetName().Name!);
        Need(q.conventional_pair_maps_with_two_bindings_each==1&&q.input_action_json_literals==1&&q.point.bindings==2&&q.click.bindings==2);
        Need(Category("<Touchscreen>/position",true)=="TOUCH_TOP_LEVEL"&&Category("<Gamepad>/a",false)=="GAMEPAD");
        Need(!StringTokens(new byte[]{0x00,0x2a}).Any());
        bool refused=false;try{StringTokens(new byte[]{0xfe}).ToList();}catch(InvalidDataException){refused=true;}Need(refused);
        Console.WriteLine("RAFT_PATH_LITERAL_SELF_TEST passed=true authored_fixture_only=true");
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
            Result? input=null;if(File.Exists(package))input=Scan(package,Package);
            var report=new{run_id=run,status="AUTHENTIC_ORIGINAL_STATIC_INPUT_LITERAL_CENSUS",original_sha_verified=true,
                original_game_assembly=game,original_input_system_provider=input,
                method_referenced_user_strings_only=true,lexical_path_categories_only=true,
                live_action_asset_identity_verified=false,serialized_scene_assets_scanned=false,all_binding_paths_recovered=false,
                live_input_repair_verified=false,original_menu_repair_verified=false,white_mesh_repair_verified=false,
                original_identifiers_or_code_exported=false,original_dll_executed=false};
            Console.WriteLine("RAFT_INPUT_PATH_LITERAL_CENSUS "+JsonSerializer.Serialize(report));return 0;
        }
        catch(Exception){Console.WriteLine("RAFT_PATH_LITERAL_CENSUS_UNAVAILABLE safe_failure=true");return 2;}
    }
}
