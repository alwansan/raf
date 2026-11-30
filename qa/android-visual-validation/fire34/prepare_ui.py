"""Dismiss only the known Android immersive-mode education dialog via normal ADB UI."""
import argparse
import io
import json
import pathlib
import re
import subprocess
import time
import xml.etree.ElementTree as ET
from PIL import Image

# Observed in all six screenshots of run 46502528819 on this exact 320x640 AVD.
# Match both dialog/button and dimmed invariant scene controls; never tap blindly.
SIGNATURE = {
    (10,10):(238,237,244), (160,80):(238,237,244),
    (10,120):(238,237,244), (160,220):(238,237,244),
    (10,240):(238,237,244), (160,245):(238,237,244),
    (250,190):(73,93,146), (230,205):(73,93,146),
    (284,205):(73,93,146), (260,225):(73,93,146),
    (80,320):(64,40,32), (240,320):(96,72,64),
    (80,474):(16,32,48), (240,474):(80,96,112),
    (80,576):(16,32,48), (240,576):(80,96,112),
}

def known_dialog(image):
    if image.size != (320,640):
        return False
    im = image.convert("RGB")
    return all(max(abs(a-b) for a,b in zip(im.getpixel(pos), rgb)) <= 3
               for pos,rgb in SIGNATURE.items())

def accessible_button(xml, size):
    if not xml:
        return None
    try:
        root=ET.fromstring(xml)
    except ET.ParseError:
        return None
    nodes=[n for n in root.iter("node")
           if n.get("package") in ("com.android.systemui","android")]
    titles=[n for n in nodes if n.get("text")=="Viewing full screen"]
    buttons=[n for n in nodes if n.get("text")=="Got it" and n.get("enabled")=="true"]
    if len(titles)!=1 or len(buttons)!=1:
        return None
    m=re.fullmatch(r"\[(\d+),(\d+)\]\[(\d+),(\d+)\]",buttons[0].get("bounds",""))
    if not m:
        return None
    l,t,r,b=map(int,m.groups())
    if not (0<=l<r<=size[0] and 0<=t<b<=size[1]):
        return None
    return ((l+r)//2,(t+b)//2)

def adb(*args, timeout=12):
    return subprocess.run(["adb",*args],check=True,capture_output=True,timeout=timeout).stdout

def screen():
    return Image.open(io.BytesIO(adb("exec-out","screencap","-p"))).convert("RGB")

def hierarchy():
    target="/data/local/tmp/raft-fire34-window.xml"
    try:
        adb("shell","uiautomator","dump",target,timeout=10)
        return adb("exec-out","cat",target)
    except (subprocess.CalledProcessError,subprocess.TimeoutExpired):
        return None
    finally:
        try:
            adb("shell","rm","-f",target,timeout=5)
        except (subprocess.CalledProcessError,subprocess.TimeoutExpired):
            pass

def control_self_test():
    image=Image.new("RGB",(320,640))
    assert not known_dialog(image)
    for pos,rgb in SIGNATURE.items():
        image.putpixel(pos,rgb)
    assert known_dialog(image)
    image.putpixel((80,320),(128,80,64))
    assert not known_dialog(image)
    assert not known_dialog(Image.new("RGB",(640,320)))
    good=b'<hierarchy><node package="com.android.systemui" text="Viewing full screen"/><node package="com.android.systemui" text="Got it" enabled="true" bounds="[225,182][296,230]"/></hierarchy>'
    assert accessible_button(good,(320,640))==(260,206)
    assert accessible_button(good.replace(b"com.android.systemui",b"org.raft.qa.fire34"),(320,640)) is None
    assert accessible_button(good.replace(b"Viewing full screen",b"Other dialog"),(320,640)) is None
    assert accessible_button(good,(240,320)) is None
    print("immersive dialog controls passed (authored, not device evidence)")

def prepare(out, rep):
    initial=screen()
    xml=hierarchy()
    pos=accessible_button(xml,initial.size)
    method="accessibility" if pos is not None else None
    if pos is None and known_dialog(initial):
        # Exact observed Android education overlay only; button bounds were inspected
        # in run 46502528819. No general coordinate fallback.
        pos=(260,206)
        method="observed-320x640-dialog-signature"
    receipt={"repeat":rep,"before_size":initial.size,"method":method or "no_known_dialog",
             "tap":pos,"initial_signature":known_dialog(initial)}
    path=out/f"r{rep}-ui-preparation.json"
    path.write_text(json.dumps(receipt,indent=2)+"\n")
    if pos is None:
        return
    initial.save(out/f"r{rep}-immersive-dialog-before.png")
    adb("shell","input","tap",str(pos[0]),str(pos[1]))
    time.sleep(1)
    after=screen()
    after.save(out/f"r{rep}-immersive-dialog-after.png")
    receipt["after_signature"]=known_dialog(after)
    receipt["after_accessible_dialog"]=accessible_button(hierarchy(),after.size) is not None
    path.write_text(json.dumps(receipt,indent=2)+"\n")
    if receipt["after_signature"] or receipt["after_accessible_dialog"]:
        raise SystemExit("Immersive confirmation remained after normal UI tap")

if __name__=="__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("--self-test",action="store_true")
    parser.add_argument("--out",type=pathlib.Path)
    parser.add_argument("--repeat",type=int)
    args=parser.parse_args()
    if args.self_test:
        control_self_test()
    elif args.out and args.repeat in (1,2):
        prepare(args.out,args.repeat)
    else:
        parser.error("provide --self-test or --out and --repeat")
