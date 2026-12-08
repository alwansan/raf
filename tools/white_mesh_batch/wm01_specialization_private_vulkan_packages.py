"""Private, SHA256-verified Ubuntu package extraction for the authored Vulkan canary.

No dpkg install, no global loader path changes, no unverified package downloads.
Signed APT metadata must already be available from the Ubuntu-only refresh.
"""
import argparse,hashlib,json,os,re,subprocess
from pathlib import Path

PACKAGES={
    "libvulkan-dev":"1.3.275.0-1build1",
    "libvulkan1":"1.3.275.0-1build1",
    "mesa-vulkan-drivers":"25.2.8-0ubuntu0.24.04.5",
    "glslang-tools":"15.1.0-2~ubuntu0.24.04.2",
    "spirv-tools":"2025.1~rc1-1~ubuntu0.24.04.2",
}
MIRRORS=("https://archive.ubuntu.com/ubuntu/","https://security.ubuntu.com/ubuntu/","https://azure.archive.ubuntu.com/ubuntu/")
def need(ok):
    if not ok:raise ValueError("private package admission mismatch")
def command(*argv):
    return subprocess.check_output(argv,text=True,timeout=20).strip()
def metadata(name,version,root):
    text=command("apt-cache","-o","Dir::Etc::sourcelist=/dev/null","-o","Dir::Etc::sourceparts="+str(root/"ubuntu-apt"),"show",name+"="+version)
    rows=[]
    for para in text.split("\n\n"):
        d={}
        for line in para.splitlines():
            if line and not line[0].isspace() and ": " in line:
                k,v=line.split(": ",1);d[k]=v
        if d.get("Package")==name and d.get("Version")==version and d.get("Architecture")=="amd64" and "Filename" in d:
            f=d.get("Filename","");h=d.get("SHA256","");n=int(d.get("Size","0"))
            need(re.fullmatch(r"pool/[a-z0-9]+/[A-Za-z0-9.+_~/:-]+[.]deb",f) is not None and all(x not in ("",".","..") for x in f.split("/")))
            need(re.fullmatch(r"[0-9a-f]{64}",h) is not None and 0<n<=100*1024*1024)
            rows.append((f,h,n))
    need(len(set(rows))==1)
    return rows[0]
def sha(path):
    h=hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda:f.read(1024*1024),b""):h.update(chunk)
    return h.hexdigest()
def fetch(name,version,root,sysroot):
    file,digest,size=metadata(name,version,root)
    print(f"WM01_PRIVATE_PACKAGE_METADATA=PASS name={name} version={version} bytes={size}",flush=True)
    out=root/(name+".deb")
    for idx,base in enumerate(MIRRORS):
        out.unlink(missing_ok=True)
        print(f"WM01_PRIVATE_PACKAGE_DOWNLOAD name={name} mirror={idx+1}",flush=True)
        rc=subprocess.run(["curl","--fail","--silent","--show-error","--location","--proto","=https","--proto-redir","=https","--connect-timeout","15","--max-time","100","--max-filesize",str(size),"--output",str(out),base+file],check=False,timeout=120).returncode
        good=rc==0 and out.is_file() and out.stat().st_size==size and sha(out)==digest
        print(f"WM01_PRIVATE_PACKAGE_DOWNLOAD_RESULT name={name} mirror={idx+1} exit={rc} integrity={str(good).lower()}",flush=True)
        if good:break
    else:raise ValueError("verified package download failed")
    for key,val in (("Package",name),("Version",version),("Architecture","amd64")):
        need(command("dpkg-deb","-f",str(out),key)==val)
    subprocess.run(["dpkg-deb","-x",str(out),str(sysroot)],check=True,timeout=90)
    print(f"WM01_PRIVATE_PACKAGE_EXTRACT=PASS name={name}",flush=True)
    return dict(name=name,version=version,bytes=size,sha256_verified=True,package_identity_verified=True)
def setup(root,out):
    root=root.resolve();need(root.is_dir() and not root.is_symlink())
    sysroot=root/"sysroot";sysroot.mkdir(mode=0o700)
    rows=[fetch(name,ver,root,sysroot) for name,ver in PACKAGES.items()]
    libs=sysroot/"usr/lib/x86_64-linux-gnu";bins=sysroot/"usr/bin"
    need((sysroot/"usr/include/vulkan/vulkan.h").is_file() and (libs/"libvulkan.so.1").is_file())
    manifests=[]
    for p in sorted((sysroot/"usr/share/vulkan/icd.d").glob("*.json")):
        d=json.loads(p.read_text())
        if Path(d.get("ICD",{}).get("library_path","")).name in ("libvulkan_lvp.so","libvulkan_lvp.so.1"):
            manifests.append((p,d))
    need(len(manifests)==1)
    p,d=manifests[0];lib=libs/Path(d["ICD"]["library_path"]).name
    need(lib.is_file() and lib.resolve().is_relative_to(sysroot))
    # Preserve all signed package manifest fields except the resolved library path.
    d["ICD"]["library_path"]=str(lib.resolve())
    selected=root/"lavapipe-icd.json";selected.write_text(json.dumps(d))
    env=dict(os.environ,LD_LIBRARY_PATH=str(libs))
    for binary in (bins/"glslangValidator",bins/"spirv-val",libs/"libvulkan.so.1",lib):
        need(binary.is_file())
        info=subprocess.check_output(["ldd",str(binary)],env=env,text=True,timeout=20)
        need("not found" not in info)
    with open(os.environ["GITHUB_ENV"],"a") as f:
        f.write(f"WM01_VULKAN_SYSROOT={sysroot}\nWM01_VULKAN_LIBS={libs}\nWM01_VULKAN_ICD={selected}\n")
    with open(os.environ["GITHUB_PATH"],"a") as f:f.write(str(bins)+"\n")
    q=dict(status="PREPARED_AUTHORED_VULKAN_PRIVATE_PACKAGE_SYSROOT",packages=rows,icd_manifest=p.name,unique_lavapipe_manifest=True,absolute_icd_library_private=True,shared_dependencies_resolved=True,global_install=False,original_payload_exported=False,actual_guest=False,real_vulkan_render_verified=False)
    out.write_text(json.dumps(q,sort_keys=True)+"\n")
    print("WM01_PRIVATE_VULKAN_PACKAGE_SETUP "+json.dumps(q,sort_keys=True),flush=True)
def main():
    p=argparse.ArgumentParser();p.add_argument("--root",type=Path,required=True);p.add_argument("--out",type=Path,required=True);a=p.parse_args();setup(a.root,a.out)
if __name__=="__main__":main()
