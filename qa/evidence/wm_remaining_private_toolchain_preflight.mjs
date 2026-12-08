// RAFT lab only. Authored preflight; no original acquisition, global package install, player or emulator.
// Usage on Ubuntu 24.04 amd64: node qa/evidence/wm_remaining_private_toolchain_preflight.mjs NEW_ROOT NDK_PATH
// NDK must be existing 27.2.12479018; toolchain artifacts stay under NEW_ROOT.
// --self-test checks parsing/negative controls without network. Source-free candidate versions for
// reflection-specific packages are selected from fresh authenticated indexes and recorded, not silently
// equated to historical versions. Actual package/NDK/runtime check requires a suitable runner.
import * as fs from 'node:fs';
import * as path from 'node:path';
import {spawnSync} from 'node:child_process';
import {createHash} from 'node:crypto';
function need(ok,m){if(!ok)throw new Error(m)}

function candidate(text){const a=text.split(/\r?\n/).map(x=>x.match(/^\s*Candidate:\s+(\S+)\s*$/)).filter(Boolean);need(a.length===1&&/^[0-9][0-9A-Za-z.+:~\-]*$/.test(a[0][1]),"signed_candidate_absent");return a[0][1]}

function metadata(text,name,version){const out=[];for(const para of text.trim().split(/\r?\n\r?\n/)){const d={};for(const line of para.split(/\r?\n/)){const m=line.match(/^([A-Za-z0-9-]+): (.*)$/);if(!m)continue;need(!(m[1] in d),"duplicate_metadata_field");d[m[1]]=m[2]}if(d.Package!==name||d.Version!==version||d.Architecture!=="amd64"||!("Filename" in d))continue;const f=d.Filename,h=d.SHA256,n=d.Size;need(/^pool\/[a-z0-9]+\/[A-Za-z0-9.+_~:/\-]+\.deb$/.test(f)&&f.split("/").every(x=>x!==""&&x!=="."&&x!==".."),"invalid_signed_filename");need(/^[a-f0-9]{64}$/.test(h??""),"invalid_signed_hash");need(/^[1-9][0-9]*$/.test(n??"")&&Number.isSafeInteger(Number(n))&&Number(n)<=100*1024*1024,"invalid_signed_size");out.push({file:f,hash:h,size:Number(n)})}need(out.length>0&&new Set(out.map(x=>JSON.stringify(x))).size===1,"missing_or_conflicting_signed_metadata");return out[0]}

function reflection(text){const q=JSON.parse(text);need(Array.isArray(q.outputs)&&q.outputs.length===1&&q.outputs[0].location===0&&q.outputs[0].type==="vec4","authored_reflection_mismatch");return true}

function selftest(){let n=0;function t(fn,expected){let ok=true;try{fn()}catch{ok=false}need(ok===expected,"selftest_"+(n+1));n++}const p="Package: spirv-tools\nVersion: 1.2-1\nArchitecture: amd64\nFilename: pool/universe/s/spirv-tools/spirv-tools_1.2-1_amd64.deb\nSHA256: "+"a".repeat(64)+"\nSize: 1234";const m=s=>metadata(s,"spirv-tools","1.2-1");
t(()=>need(m(p).size===1234,"size"),true);t(()=>m(p+"\n\n"+p),true);t(()=>m(p+"\n\n"+p.replace("1234","1235")),false);t(()=>m(p.replace("amd64\n","arm64\n")),false);t(()=>m(p.replace("1.2-1\n","1.2-2\n")),false);t(()=>m(p.replace("pool/universe/s/","pool/../s/")),false);t(()=>m(p.replace("pool/universe/s/","https://evil.example/")),false);t(()=>m(p.replace("a".repeat(64),"x".repeat(64))),false);t(()=>m(p.replace("1234","0")),false);t(()=>m(p.replace("1234","104857601")),false);t(()=>m(p+"\nSize: 1234"),false);t(()=>need(candidate("  Installed: (none)\n  Candidate: 1:2.3~noble-1\n")==="1:2.3~noble-1","candidate"),true);t(()=>candidate("Candidate: (none)"),false);t(()=>candidate("Candidate: 1\nCandidate: 2"),false);t(()=>reflection('{"outputs":[{"location":0,"type":"vec4"}]}'),true);t(()=>reflection('{"outputs":[{"location":1,"type":"vec4"}]}'),false);t(()=>reflection('{"outputs":[{"location":0,"type":"vec3"}]}'),false);return {passed:n,total:n}}

const pins={"libvulkan-dev":"1.3.275.0-1build1","spirv-tools":"2025.1~rc1-1~ubuntu0.24.04.2","glslang-tools":"15.1.0-2~ubuntu0.24.04.2","vkd3d-compiler":null,"libvkd3d-shader1":null,"spirv-cross":null};
const mirrors=["https://archive.ubuntu.com/ubuntu/","https://security.ubuntu.com/ubuntu/","https://azure.archive.ubuntu.com/ubuntu/"];
function main(root,ndk){
  need(root&&ndk,"usage_NEW_ROOT_NDK_PATH");root=path.resolve(root);ndk=path.resolve(ndk);
  need(!fs.existsSync(root),"root_must_be_new");
  const os=fs.readFileSync("/etc/os-release","utf8");need(/^ID=ubuntu$/m.test(os)&&/^VERSION_ID="?24\.04"?$/m.test(os)&&process.arch==="x64","ubuntu_24_04_amd64_required");
  fs.mkdirSync(root,{mode:0o700});
  let phase="initial";const q={status:"INCONCLUSIVE",scope:"AUTHORED_PRIVATE_TOOLCHAIN_PREFLIGHT",packages:[],signed_index:false,header_compile:false,spirv_compile_validate_reflect:false,vkd3d_version_probe:false,global_install:false,original_source_acquired:false,actual_guest:false,game_runtime:false,XAPK:false};
  const mark=(p,state,rc=0)=>console.log("WM01_PREFLIGHT_PHASE "+JSON.stringify({phase:p,state,exit:rc}));
  function command(p,program,args,ms,env=process.env){
    phase=p;mark(p,"START");const r=spawnSync(program,args,{env,timeout:ms,encoding:"utf8",maxBuffer:8*1024*1024,stdio:["ignore","pipe","pipe"]});
    const rc=r.error?.code==="ETIMEDOUT"?124:r.status??125;mark(p,rc===0?"PASS":"FAIL",rc);need(rc===0,p+"_exit_"+rc);return r.stdout;
  }
  try{
    const mk=n=>{const p=path.join(root,n);fs.mkdirSync(p,{recursive:true,mode:0o700});return p;};
    const lists=mk("lists"),archives=mk("archives"),sys=mk("sysroot"),debs=mk("debs");
    mk("lists/partial");mk("archives/partial");const status=path.join(root,"status");fs.writeFileSync(status,"");
    const key="/usr/share/keyrings/ubuntu-archive-keyring.gpg";need(fs.statSync(key).isFile(),"trusted_ubuntu_keyring_missing");
    const sources=path.join(root,"ubuntu.sources");
    fs.writeFileSync(sources,"Types: deb\nURIs: https://archive.ubuntu.com/ubuntu/\nSuites: noble noble-updates\nComponents: main universe\nArchitectures: amd64\nSigned-By: "+key+"\n\nTypes: deb\nURIs: https://security.ubuntu.com/ubuntu/\nSuites: noble-security\nComponents: main universe\nArchitectures: amd64\nSigned-By: "+key+"\n");
    // APT_CONFIG is parsed before system config parts; keep lists/cache/status and config local.
    const conf=path.join(root,"apt.conf");
    const quote=s=>'"'+s.replaceAll("\\","\\\\").replaceAll('"','\\"')+'"';
    fs.writeFileSync(conf,[
      'Dir::Etc::main "/dev/null";','Dir::Etc::parts "-";','Dir::Etc::sourceparts "-";',
      "Dir::Etc::sourcelist "+quote(sources)+";","Dir::State::lists "+quote(lists)+";","Dir::State::status "+quote(status)+";",
      "Dir::Cache::archives "+quote(archives)+";","Dir::Cache::pkgcache "+quote(path.join(root,"pkgcache.bin"))+";","Dir::Cache::srcpkgcache "+quote(path.join(root,"srcpkgcache.bin"))+";",
      'APT::Architecture "amd64";','APT::Architectures { "amd64"; };','Acquire::AllowInsecureRepositories "false";',
      'Acquire::Check-Valid-Until "true";','Acquire::Retries "1";','Acquire::https::Timeout "20";','APT::Update::Error-Mode "any";'
    ].join("\n")+"\n");
    const aptEnv={...process.env,APT_CONFIG:conf,LC_ALL:"C"};
    command("signed_index_refresh","apt-get",["update","-qq"],180000,aptEnv);q.signed_index=true;
    for(const [name,pin] of Object.entries(pins)){
      const version=pin??candidate(command("candidate_"+name,"apt-cache",["policy",name],20000,aptEnv));
      const d=metadata(command("metadata_"+name,"apt-cache",["show",name+"="+version],20000,aptEnv),name,version);
      const out=path.join(debs,name+".deb");let ok=false;
      for(let i=0;i<mirrors.length;i++){
        fs.rmSync(out,{force:true});
        try{
          command("download_"+name+"_"+(i+1),"curl",["--fail","--silent","--show-error","--location","--proto","=https","--proto-redir","=https","--connect-timeout","15","--max-time","100","--max-filesize",String(d.size),"--output",out,mirrors[i]+d.file],120000);
          phase="integrity_"+name;ok=fs.statSync(out).isFile()&&fs.statSync(out).size===d.size&&createHash("sha256").update(fs.readFileSync(out)).digest("hex")===d.hash;
          mark(phase,ok?"PASS":"FAIL",ok?0:2);if(ok)break;
        }catch(e){mark("mirror_"+name+"_"+(i+1),"REJECT",2)}
      }
      need(ok,"verified_download_failed_"+name);
      for(const [k,v] of [["Package",name],["Version",version],["Architecture","amd64"]])need(command("identity_"+name+"_"+k,"dpkg-deb",["-f",out,k],20000).trim()===v,"package_identity_"+name);
      command("extract_"+name,"dpkg-deb",["-x",out,sys],90000);
      q.packages.push({name,version,bytes:d.size,sha256:d.hash,sha256_verified:true,identity_verified:true,historical_version_pinned:pin!==null});
    }
    const lib=path.join(sys,"usr/lib/x86_64-linux-gnu"),bin=path.join(sys,"usr/bin"),inc=path.join(sys,"usr/include");
    const env={...process.env,LC_ALL:"C",LD_LIBRARY_PATH:lib};
    for(const n of ["glslangValidator","spirv-val","spirv-cross","vkd3d-compiler"]){const p=path.join(bin,n);need(fs.statSync(p).isFile(),"missing_tool_"+n);need(!command("dependencies_"+n,"ldd",[p],20000,env).includes("not found"),"missing_dependency_"+n);}
    phase="ndk_revision";need(/^Pkg\.Revision\s*=\s*27\.2\.12479018\s*$/m.test(fs.readFileSync(path.join(ndk,"source.properties"),"utf8")),"ndk_revision_mismatch");
    const clang=path.join(ndk,"toolchains/llvm/prebuilt/linux-x86_64/bin/x86_64-linux-android30-clang++");
    const cpp=path.join(root,"headers.cpp"),so=path.join(root,"headers.so");
    fs.writeFileSync(cpp,'#include <vulkan/vulkan.h>\n#include <vulkan/vk_layer.h>\nextern "C" unsigned authored_header_probe(){return VK_API_VERSION_1_1;}\n');
    command("ndk_header_compile",clang,["-std=c++17","-shared","-fPIC","-Wl,--no-undefined","-I"+inc,cpp,"-o",so],90000);
    need(/Machine:.*Advanced Micro Devices X86-64/.test(command("ndk_elf","readelf",["-h",so],20000,env)),"ndk_wrong_elf");q.header_compile=true;
    const frag=path.join(root,"probe.frag"),spv=path.join(root,"probe.spv");
    fs.writeFileSync(frag,"#version 450\nlayout(location=0) out vec4 color;\nvoid main(){color=vec4(1.0);}\n");
    command("glslang",path.join(bin,"glslangValidator"),["-V","--target-env","vulkan1.1",frag,"-o",spv],60000,env);
    command("spirv_validate",path.join(bin,"spirv-val"),["--target-env","vulkan1.1",spv],30000,env);
    phase="reflect";reflection(command("reflect",path.join(bin,"spirv-cross"),[spv,"--reflect"],30000,env));q.spirv_compile_validate_reflect=true;
    command("vkd3d_version",path.join(bin,"vkd3d-compiler"),["--version"],20000,env);q.vkd3d_version_probe=true;
    q.status="PASS";q.toolchain_root=sys;
  }catch(e){q.failed_phase=phase;q.failure_category=String(e.message).match(/^[A-Za-z0-9_+-]{1,120}$/)?.[0]??"bounded_preflight_failure";process.exitCode=2;}
  fs.writeFileSync(path.join(root,"preflight-receipt.json"),JSON.stringify(q,null,2)+"\n");
  console.log("WM01_PRIVATE_TOOLCHAIN_PREFLIGHT "+JSON.stringify(q));
}
try{if(process.argv[2]==="--self-test")console.log(JSON.stringify(selftest()));else main(process.argv[2],process.argv[3]);}catch(e){console.error("REJECT: "+String(e.message));process.exitCode=2;}
