"""Execute actual authored pointer methods with strict input/device doubles.

Tests left-button output and legacy key merging; not a Unity event-loop test.
"""
import argparse
from pathlib import Path
import shutil


def method(source, signature):
    if source.count(signature) != 1:
        raise ValueError('Ambiguous authored pointer method')
    start = source.index(signature)
    opening = source.index('{', start)
    depth = 0
    for end in range(opening, len(source)):
        if source[end] == '{': depth += 1
        elif source[end] == '}':
            depth -= 1
            if depth == 0: return source[start:end + 1]
    raise ValueError('Incomplete authored pointer method')


HARNESS = r'''
using System;
using System.Collections.Generic;
using RaftAndroid.Platform;
enum KeyCode { Mouse0=323, Mouse1, Mouse2, Mouse3, Space=32 }
static class AndroidPhysicalMouseCapture {
 public static int target=-1, phase;
 public static bool GetMouseButton(int button) => button==target && phase==0;
 public static bool GetMouseButtonDown(int button) => button==target && phase==1;
 public static bool GetMouseButtonUp(int button) => button==target && phase==2;
}
enum MouseButton { Left = 0, Right = 1 }
struct Vector2 { public float x, y; }
struct MouseState {
 public Vector2 position, delta; public int buttons;
 public MouseState WithButton(MouseButton button, bool pressed) {
  buttons = pressed ? buttons | (1 << (int)button) : buttons & ~(1 << (int)button); return this;
 }
}
class Mouse : InputDevice {}
static class Input {
 public static bool physical;
 public static bool GetKey(KeyCode key) => physical;
 public static bool GetKeyDown(KeyCode key) => physical;
 public static bool GetKeyUp(KeyCode key) => physical;
}
static class Time { public static int frameCount = 10; }
static class InputSystem {
 public static List<InputDevice> devices=new List<InputDevice>();
 public static List<MouseState> states = new List<MouseState>();
 public static void QueueStateEvent(Mouse mouse, MouseState state) { states.Add(state); }
}
class AndroidTouchPointer {
 static AndroidTouchPointer instance;
 Mouse mouse = new Mouse(); Vector2 position;
 TouchPointerButtons buttons = new TouchPointerButtons(_ => {});
 int pressedFrame = -1, releasedFrame = -1;
__METHODS__
 static int checks;
 static void Require(bool value) { checks++; if (!value) throw new Exception("Pointer mapping failed: " + checks); }
 static void Main() {
  instance = new AndroidTouchPointer();
  foreach (bool synthetic in new[] { false, true })
  foreach (bool physical in new[] { false, true })
  foreach (KeyCode key in Enum.GetValues(typeof(KeyCode))) {
   instance.buttons.Hold(synthetic); instance.pressedFrame = instance.releasedFrame = synthetic ? Time.frameCount : -1;
   Input.physical = physical;
   bool expected = physical || (key == KeyCode.Mouse0 && synthetic);
   Require(GetKey(key) == expected); Require(GetKeyDown(key) == expected); Require(GetKeyUp(key) == expected);
  }
  instance.buttons.Hold(true); instance.Send(new Vector2());
  Require(InputSystem.states.Count == 1 && InputSystem.states[0].buttons == 1);
  instance.buttons.Hold(false); instance.Send(new Vector2());
  Require(InputSystem.states[1].buttons == 0);
  instance.mouse.added = false; instance.Send(new Vector2()); Require(InputSystem.states.Count == 2);
  instance = null; Input.physical = false; Require(!GetKey(KeyCode.Mouse0));
  for(int i=0;i<3;i++) for(int p=0;p<3;p++) {
   AndroidPhysicalMouseCapture.target=i; AndroidPhysicalMouseCapture.phase=p;
   foreach(KeyCode key in Enum.GetValues(typeof(KeyCode))) {
    bool match=(int)key==323+i;
    Require(GetKey(key)==(match && p==0));
    Require(GetKeyDown(key)==(match && p==1));
    Require(GetKeyUp(key)==(match && p==2));
   }
  }
  Input.physical = true; Require(GetKey(KeyCode.Mouse1) && GetKeyDown(KeyCode.Space) && GetKeyUp(KeyCode.Mouse2));
  new Reconnect().Test();
  Console.WriteLine("RAFT_TOUCH_POINTER_MOUSE_MAPPING checks=" + checks + " syntheticButton=left legacyKey=Mouse0 physicalDevicesPreserved=true actualUnityDeviceExecution=false");
 }
}
'''

ROUTING = r'''
namespace UnityEngine.InputSystem.Users {
 class InputUser {
  public bool valid=true;
  public static List<int> all=new List<int>{1};
  public static int? FindUserPairedToDevice(Mouse m)=>m.paired ? 1 : (int?)null;
  public static void PerformPairingWithDevice(Mouse m,InputUser u){m.paired=true;}
 }
}
class InputDevice {
 public bool native=true,added=true,enabled=true,paired;
 public string layout;
 public PlayerInput owner;
}
class Control {
 public bool wasPressedThisFrame;
 public float sqrMagnitude;
 public Control ReadValue()=>this;
}
class Gamepad:InputDevice {
 public static List<Gamepad> all=new List<Gamepad>();
 public Control buttonSouth=new(),buttonNorth=new(),buttonWest=new(),buttonEast=new(),
 startButton=new(),selectButton=new(),leftShoulder=new(),rightShoulder=new(),leftTrigger=new(),
 rightTrigger=new(),leftStickButton=new(),rightStickButton=new(),dpad=new(),leftStick=new(),rightStick=new();
}
class Keyboard:InputDevice {public static Keyboard current=new();public Control anyKey=new();}
class Map {public string name="UI";}
class PlayerInput {
 public static List<PlayerInput> all=new();
 public UnityEngine.InputSystem.Users.InputUser user=new();
 public bool actions=true,inputIsActive=true,neverAutoSwitchControlSchemes,hasMissingRequiredDevices;
 public static implicit operator bool(PlayerInput p)=>p!=null;
 public Map currentActionMap=new();
 public string currentControlScheme="Gamepad";
 public List<InputDevice> paired=new();
 public static PlayerInput FindFirstPairedToDevice(InputDevice d)=>d.owner;
 public T GetDevice<T>() where T:InputDevice=>paired.Find(d=>d is T) as T;
 public bool SwitchCurrentControlScheme(params InputDevice[] ds) {
  if(ds.Length==1 && ds[0] is Gamepad) currentControlScheme="Gamepad";
  else if(ds.Length==2 && ds[0] is Keyboard && ds[1] is Mouse)currentControlScheme="Keyboard&Mouse";
  else return false;
  paired=new(ds);return true;
 }
}
class Debug { public static void Log(string s){} }
class PhysicalMouseButtonWheelFrame {public struct Snapshot {public int DownMask;public float Vertical,Horizontal;}}
class Reconnect {
 bool focused=true,paused;
 int deviceReports;
 PhysicalMouseButtonWheelFrame.Snapshot frame;
 bool TryCapturedFrame(out PhysicalMouseButtonWheelFrame.Snapshot s){s=frame;return true;}
 __ROUTING__
 public void Test(){
  var p=new PlayerInput();PlayerInput.all.Add(p);
  var pad=new Gamepad();Gamepad.all.Add(pad);
  var cursor=new Mouse{native=false,layout="VirtualMouse"};
  var touch=new Mouse{native=false,layout="Mouse"};
  var mouse=new Mouse();InputSystem.devices.AddRange(new[]{touch,cursor,mouse});
  p.paired.Add(new Gamepad{added=false});
  pad.leftStick.sqrMagnitude=.1f;RoutePhysicalInput();
  if(cursor.paired||p.GetDevice<Gamepad>()==pad)throw new Exception("Drift");
  pad.buttonSouth.wasPressedThisFrame=true;
  p.currentActionMap.name="NoInput";RoutePhysicalInput();
  if(cursor.paired||p.GetDevice<Gamepad>()==pad)throw new Exception("NoInput");
  p.currentActionMap.name="UI";RoutePhysicalInput();
  if(!cursor.paired||touch.paired||p.GetDevice<Gamepad>()!=pad)throw new Exception("Pad replacement");
  pad.buttonSouth.wasPressedThisFrame=false;
  foreach(int mask in new[]{1,2,4,0}){
   p.currentControlScheme="Gamepad";p.paired=new(){pad};
   frame=new(){DownMask=mask,Vertical=mask==0 ? -1 : 0};
   RoutePhysicalInput();
   if(p.GetDevice<Mouse>()!=mouse||p.GetDevice<Keyboard>()!=Keyboard.current)throw new Exception("Desktop switch");
  }
  frame=default;pad.buttonWest.wasPressedThisFrame=true;
  pad.owner=new PlayerInput();RoutePhysicalInput();
  if(p.currentControlScheme!="Keyboard&Mouse")throw new Exception("Foreign device");
  pad.owner=null;pad.native=false;RoutePhysicalInput();
  if(p.currentControlScheme!="Keyboard&Mouse")throw new Exception("Synthetic pad");
  pad.native=true;RoutePhysicalInput();
  if(p.GetDevice<Gamepad>()!=pad)throw new Exception("Return to pad");
  Console.WriteLine("RAFT_SCHEME_ROUTE_PASS simulated=true");
 }
}
'''


def generate(output, root=Path('.')):
    runtime = root / 'android-port/Runtime/Platform'
    source = (runtime / 'AndroidTouchPointer.cs').read_text()
    signatures = ['private void Send(Vector2 delta)'] + [
        'public static bool ' + name + '(KeyCode key)' for name in ('GetKey', 'GetKeyDown', 'GetKeyUp')]
    actual = '\n'.join(method(source, signature) for signature in signatures)
    output.mkdir(parents=True, exist_ok=False)
    bridge=(runtime / 'AndroidPhysicalMouseCapture.cs').read_text()
    routing='\n'.join(method(bridge, s) for s in ('private static bool Eligible(',
        'private static void RestorePadCursor(', 'private void RoutePhysicalInput()'))
    (output / 'Program.cs').write_text(HARNESS.replace('__METHODS__', actual)+
                                      ROUTING.replace('__ROUTING__',routing))
    shutil.copy2(runtime / 'TouchPointerButtons.cs', output / 'TouchPointerButtons.cs')
    (output / 'Mapping.csproj').write_text('<Project Sdk="Microsoft.NET.Sdk"><PropertyGroup><OutputType>Exe</OutputType><TargetFramework>net8.0</TargetFramework><LangVersion>9.0</LangVersion></PropertyGroup></Project>')


if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--output', type=Path, required=True)
    a = p.parse_args()
    generate(a.output)
