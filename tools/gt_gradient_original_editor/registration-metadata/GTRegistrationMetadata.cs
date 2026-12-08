// Read-only reflection metadata census shared by authored and original arms.
// Do not instantiate attributes, invoke original methods, or emit identifiers.
using System;
using System.IO;
using System.Linq;
using System.Collections.Generic;
using System.Reflection;
using System.Security.Cryptography;
using UnityEngine;
public static class GTRegistrationMetadata {
    [Serializable] public class Counts {
        public int state,total;
        public int[] categories=new int[9];
    }
    [Serializable] public class TypePopulation {
        public int state,total,loaded,missing,loaderErrors,classificationErrors,scriptable,concreteScriptable,visibleConcreteScriptable;
    }
    [Serializable] public class Result {
        public int state,failureStage,exactLoadedAssemblies,exactByteAssemblies,exactTypeMatches;
        public bool typeOwnedByAssembly,moduleOwnedByAssembly,manifestModuleExact,moduleVersionIdPresent,metadataTokenIsTypeDef;
        public int modules,assemblyFlags,typeFlags;
        public bool publicType,visibleType,nestedType,classType,abstractType,sealedType,genericType,openGenericType,
                    serializableType,importType,specialNameType,scriptableType;
        public int baseDepth,scriptableBaseDepth,unityObjectBaseDepth,systemObjectBaseDepth,sameAssemblyBases,otherAssemblyBases;
        public int referenceState,referenceCount,coreReferenceNameMatches,coreReferenceIdentityMatches;
        public int[] referenceCategories=new int[7];
        public Counts assemblyAttributes=new Counts(),typeAttributes=new Counts();
        public TypePopulation population=new TypePopulation();
        public bool originalMethodInvoked,attributeInstantiated,actualOriginalImportVerified,production,device,XAPK;
    }
    static void Need(bool v) { if(!v)throw new InvalidOperationException("GT metadata bound"); }
    static bool Bytes(Assembly a,string sha) {
        try {
            if(String.IsNullOrEmpty(a.Location)||!File.Exists(a.Location))return false;
            var info=new FileInfo(a.Location);if(info.Length<=0||info.Length>256L*1024*1024)return false;
            using(var f=File.OpenRead(a.Location))using(var h=SHA256.Create())
                return BitConverter.ToString(h.ComputeHash(f)).Replace("-","").ToLowerInvariant()==sha;
        }catch(Exception){return false;}
    }
    static int RefCategory(string name) {
        if(name=="mscorlib"||name=="netstandard")return 0;
        if(name=="System"||name.StartsWith("System.",StringComparison.Ordinal))return 1;
        if(name=="UnityEngine"||name=="UnityEngine.CoreModule")return 2;
        if(name.StartsWith("UnityEngine.",StringComparison.Ordinal))return 3;
        if(name=="UnityEditor"||name.StartsWith("UnityEditor.",StringComparison.Ordinal))return 4;
        if(name.StartsWith("Unity.",StringComparison.Ordinal))return 5;
        return 6;
    }
    static int AttributeCategory(Type type) {
        string full=type.FullName??"",ns=type.Namespace??"";
        if(full=="System.Runtime.CompilerServices.CompilationRelaxationsAttribute"||
           full=="System.Runtime.CompilerServices.RuntimeCompatibilityAttribute"||
           full=="System.Runtime.CompilerServices.CompilerGeneratedAttribute")return 0;
        if(full=="System.Diagnostics.DebuggableAttribute")return 1;
        if(full=="System.Runtime.Versioning.TargetFrameworkAttribute")return 2;
        if(full=="System.Runtime.CompilerServices.InternalsVisibleToAttribute")return 3;
        if(ns=="System.Reflection")return 4;
        if(ns=="System.Runtime.InteropServices")return 5;
        if(ns=="UnityEngine"||ns.StartsWith("UnityEngine.",StringComparison.Ordinal))return 6;
        if(ns=="System"||ns.StartsWith("System.",StringComparison.Ordinal))return 7;
        return 8;
    }
    static Counts Attributes(Func<IList<CustomAttributeData>> get) {
        var r=new Counts();
        try {
            var attrs=get();Need(attrs!=null&&attrs.Count<=4096);
            foreach(var x in attrs)r.categories[AttributeCategory(x.AttributeType)]++;
            r.total=attrs.Count;r.state=1;return r;
        }catch(Exception){return new Counts{state=2};}
    }
    static TypePopulation Population(Assembly a) {
        var q=new TypePopulation();Type[] types;
        try {types=a.GetTypes();q.state=1;}
        catch(ReflectionTypeLoadException e) {
            types=e.Types;q.state=2;q.loaderErrors=e.LoaderExceptions==null?0:e.LoaderExceptions.Length;
        }catch(Exception){return new TypePopulation{state=3};}
        if(types==null||types.Length>200000||q.loaderErrors>200000)return new TypePopulation{state=3};
        q.total=types.Length;
        foreach(var t in types) {
            if(t==null){q.missing++;continue;}
            q.loaded++;
            try {
                if(!typeof(ScriptableObject).IsAssignableFrom(t))continue;
                q.scriptable++;
                if(t.IsAbstract||t.ContainsGenericParameters||!t.IsClass)continue;
                q.concreteScriptable++;
                if(t.IsVisible)q.visibleConcreteScriptable++;
            }catch(Exception){q.classificationErrors++;}
        }
        return q;
    }
    public static Result Capture(string assembly,string fullName,string sha) {
        var r=new Result{state=2,failureStage=1};
        try {
            Need(!String.IsNullOrEmpty(assembly)&&!String.IsNullOrEmpty(fullName)&&sha!=null&&sha.Length==64);
            var loaded=AppDomain.CurrentDomain.GetAssemblies();Need(loaded.Length<=4096);
            var matches=loaded.Where(x=>x.GetName().Name==assembly).ToArray();
            r.exactLoadedAssemblies=matches.Length;
            var exact=matches.Where(x=>Bytes(x,sha)).ToArray();
            r.exactByteAssemblies=exact.Length;
            Need(matches.Length==1&&exact.Length==1);
            var a=exact[0];var t=a.GetType(fullName,false,false);
            r.exactTypeMatches=t!=null&&t.FullName==fullName?1:0;Need(r.exactTypeMatches==1);
            r.failureStage=2;
            r.typeOwnedByAssembly=t.Assembly==a;r.moduleOwnedByAssembly=t.Module.Assembly==a;
            r.manifestModuleExact=t.Module==a.ManifestModule;
            r.moduleVersionIdPresent=t.Module.ModuleVersionId!=Guid.Empty;
            r.metadataTokenIsTypeDef=(t.MetadataToken&unchecked((int)0xff000000))==0x02000000&&(t.MetadataToken&0x00ffffff)!=0;
            var modules=a.GetModules(false);Need(modules.Length>0&&modules.Length<=256);r.modules=modules.Length;
            r.assemblyFlags=(int)a.GetName().Flags;r.typeFlags=(int)t.Attributes;
            r.publicType=t.IsPublic;r.visibleType=t.IsVisible;r.nestedType=t.IsNested;r.classType=t.IsClass;
            r.abstractType=t.IsAbstract;r.sealedType=t.IsSealed;r.genericType=t.IsGenericType;
            r.openGenericType=t.ContainsGenericParameters;r.serializableType=t.IsSerializable;
            r.importType=t.IsImport;r.specialNameType=t.IsSpecialName;
            r.scriptableType=typeof(ScriptableObject).IsAssignableFrom(t);
            r.failureStage=3;
            var seen=new HashSet<Type>();var b=t.BaseType;
            while(b!=null) {
                Need(seen.Add(b)&&r.baseDepth<64);r.baseDepth++;
                if(b==typeof(ScriptableObject))r.scriptableBaseDepth=r.baseDepth;
                if(b==typeof(UnityEngine.Object))r.unityObjectBaseDepth=r.baseDepth;
                if(b==typeof(object))r.systemObjectBaseDepth=r.baseDepth;
                if(b.Assembly==a)r.sameAssemblyBases++;else r.otherAssemblyBases++;
                b=b.BaseType;
            }
            r.failureStage=4;
            try {
                var refs=a.GetReferencedAssemblies();Need(refs.Length<=4096);
                var core=typeof(ScriptableObject).Assembly.GetName();
                foreach(var item in refs) {
                    Need(!String.IsNullOrEmpty(item.Name));
                    r.referenceCategories[RefCategory(item.Name)]++;
                    if(item.Name==core.Name)r.coreReferenceNameMatches++;
                    if(item.FullName==core.FullName)r.coreReferenceIdentityMatches++;
                }
                r.referenceCount=refs.Length;r.referenceState=1;
            }catch(Exception){
                r.referenceState=2;r.referenceCount=0;r.coreReferenceNameMatches=0;r.coreReferenceIdentityMatches=0;
                r.referenceCategories=new int[7];
            }
            r.assemblyAttributes=Attributes(()=>CustomAttributeData.GetCustomAttributes(a));
            r.typeAttributes=Attributes(()=>CustomAttributeData.GetCustomAttributes(t));
            r.population=Population(a);
            r.state=1;r.failureStage=0;
        }catch(Exception){ /* Return bounded stages, never exception text or names. */ }
        return r;
    }
    public static void Write(string dir,string assembly,string fullName,string sha) {
        var file=Path.Combine(dir,"registration-metadata.json");
        Need(!File.Exists(file));
        File.WriteAllText(file,JsonUtility.ToJson(Capture(assembly,fullName,sha)));
    }
}
