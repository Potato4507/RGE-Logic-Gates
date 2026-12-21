import ctypes, ctypes.wintypes as W
USER = ctypes.windll.user32
try: USER.SetProcessDpiAwarenessContext(ctypes.c_void_p(-4))
except Exception: pass
USER.GetForegroundWindow.restype = W.HWND
USER.IsWindow.argtypes = [W.HWND]
USER.SetForegroundWindow.argtypes = [W.HWND]
USER.ShowWindow.argtypes = [W.HWND, ctypes.c_int]
USER.GetAsyncKeyState.argtypes = [ctypes.c_int]
USER.GetClientRect.argtypes = [W.HWND,ctypes.POINTER(W.RECT)]
USER.ClientToScreen.argtypes = [W.HWND,ctypes.POINTER(W.POINT)]
USER.GetWindowTextW.argtypes = [W.HWND,W.LPWSTR,ctypes.c_int]
USER.IsWindowVisible.argtypes = [W.HWND]
USER.WindowFromPoint.argtypes = [W.POINT]
USER.WindowFromPoint.restype = W.HWND
USER.GetAncestor.argtypes = [W.HWND,ctypes.c_uint]
USER.GetAncestor.restype = W.HWND
# Use native input packets for both movement and button events. SetCursorPos
# alone can move the Windows pointer without updating a game's input position.
class MouseInput(ctypes.Structure):
    _fields_=[('dx',W.LONG),('dy',W.LONG),('mouseData',W.DWORD),
              ('dwFlags',W.DWORD),('time',W.DWORD),('dwExtraInfo',ctypes.c_size_t)]
class InputUnion(ctypes.Union):
    _fields_=[('mi',MouseInput),('padding',ctypes.c_byte*32)]
class NativeInput(ctypes.Structure):
    _fields_=[('type',W.DWORD),('u',InputUnion)]
USER.SendInput.argtypes=[W.UINT,ctypes.POINTER(NativeInput),ctypes.c_int]
USER.SendInput.restype=W.UINT

def mouse_packet(flags,dx=0,dy=0,data=0):
    packet=NativeInput(0,InputUnion(mi=MouseInput(dx,dy,data,flags,0,0)))
    if USER.SendInput(1,ctypes.byref(packet),ctypes.sizeof(packet))!=1:
        raise RuntimeError('Windows rejected the mouse input packet.')

def find_roblox():
    found=[]
    @ctypes.WINFUNCTYPE(W.BOOL,W.HWND,W.LPARAM)
    def enum(hwnd,_):
        title=ctypes.create_unicode_buffer(512); USER.GetWindowTextW(hwnd,title,512)
        if title.value=='Roblox' and USER.IsWindowVisible(hwnd): found.append(hwnd)
        return True
    USER.EnumWindows(enum,0)
    if len(found)!=1: raise RuntimeError('Open one Roblox Player window with the RGE Editor visible, then try again.')
    return found[0]

