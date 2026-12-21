"""Submit one line at a time to the Roblox RGE command box. No game memory access."""
from pathlib import Path
import sys
import ctypes, ctypes.wintypes as W
import json, queue, threading, time, tkinter as tk
from tkinter import filedialog, ttk
import pyperclip
from native import USER, mouse_packet, NativeInput, InputUnion, find_roblox

ROOT=Path(__file__).resolve().parent
SETTINGS=ROOT/'command-runner-settings.json'
USER.GetCursorPos.argtypes=[ctypes.POINTER(W.POINT)]
USER.ScreenToClient.argtypes=[W.HWND,ctypes.POINTER(W.POINT)]
USER.GetSystemMetrics.argtypes=[ctypes.c_int]
USER.MapVirtualKeyW.argtypes=[W.UINT,W.UINT]

class KeyboardInput(ctypes.Structure):
    _fields_=[('wVk',W.WORD),('wScan',W.WORD),('dwFlags',W.DWORD),
              ('time',W.DWORD),('dwExtraInfo',ctypes.c_size_t)]
class KeyUnion(ctypes.Union):
    _fields_=[('ki',KeyboardInput),('padding',ctypes.c_byte*32)]
class KeyPacket(ctypes.Structure):
    _fields_=[('type',W.DWORD),('u',KeyUnion)]

def key(vk,up=False):
    packet=KeyPacket(1,KeyUnion(ki=KeyboardInput(0,USER.MapVirtualKeyW(vk,0),8|(2 if up else 0),0,0)))
    # Cast to the ABI-equivalent INPUT pointer used by the common input helper.
    if USER.SendInput(1,ctypes.cast(ctypes.byref(packet),ctypes.POINTER(NativeInput)),ctypes.sizeof(packet))!=1:
        raise RuntimeError('Windows rejected keyboard input.')

def chord(vk,control=False):
    if control: key(0x11)
    try:
        key(vk)
        try: time.sleep(.045)
        finally: key(vk,True)
    finally:
        if control: key(0x11,True)

from formats import read_commands

def main():
    root=tk.Tk(); root.title('RGE Command Runner'); root.geometry('720x510')
    events=queue.Queue(); stop=threading.Event(); pause=threading.Event()
    state={'commands':[],'next':0,'running':False,'target':None,'path':''}
    try:
        saved=json.loads(SETTINGS.read_text()); state['target']=saved.get('target')
    except (OSError,ValueError): pass
    pathvar=tk.StringVar(); status=tk.StringVar(value='Choose a text file. F6 sets the input box; F7 runs or pauses; Esc stops.')
    progress=tk.StringVar(value='No file loaded'); targetvar=tk.StringVar()
    delayvar=tk.StringVar(value='0.25')
    def target_label():
        targetvar.set('Command box: '+(str(tuple(state['target'])) if state['target'] else 'default bottom command bar; use F6 to calibrate'))
    def save_settings(): SETTINGS.write_text(json.dumps({'target':state['target']},indent=2))
    def load(path):
        if state['running']: return
        try: commands=read_commands(path)
        except Exception as e: status.set(str(e)); return
        state.update(commands=commands,next=0,path=str(path)); pathvar.set(str(path))
        preview.config(state='normal'); preview.delete('1.0','end')
        preview.insert('1.0','\n'.join(f'{n:>4}  {line}' for n,line in commands)); preview.config(state='disabled')
        progress.set(f'0 / {len(commands)} submitted'); status.set('Ready. Focus Roblox RGE and press F7.')
    def choose():
        path=filedialog.askopenfilename(title='Choose RGE commands',filetypes=[('Text files','*.txt'),('All files','*.*')])
        if path: load(path)
    def calibrate():
        if state['running']: status.set('Stop the current run before setting the command box.'); return
        try:
            hwnd=find_roblox()
            if USER.GetForegroundWindow()!=hwnd: raise RuntimeError('Focus Roblox and hover over its command input, then press F6.')
            p=W.POINT(); USER.GetCursorPos(ctypes.byref(p))
            if USER.GetAncestor(USER.WindowFromPoint(p),2)!=hwnd: raise RuntimeError('The cursor must be over Roblox.')
            USER.ScreenToClient(hwnd,ctypes.byref(p)); state['target']=[p.x,p.y]
            save_settings(); target_label(); status.set('Input box location saved. Press F7 to submit the file.')
        except Exception as e: status.set(str(e))
    def start(hotkey=False):
        if state['running']:
            if pause.is_set(): pause.clear(); status.set('Resuming…')
            else: pause.set(); status.set('Pausing after the current command. F7 resumes; Esc stops.')
            return
        if not state['commands']: status.set('Choose a .txt file first.'); return
        if state['next']>=len(state['commands']): status.set('File completed. Choose a file again to reset progress.'); return
        try:
            delay=float(delayvar.get())
            if not .1<=delay<=10: raise ValueError('Use a delay between 0.1 and 10 seconds.')
            hwnd=find_roblox()
            if hotkey and USER.GetForegroundWindow()!=hwnd: raise RuntimeError('Focus Roblox first, then press F7.')
        except Exception as e: status.set(str(e)); return
        stop.clear(); pause.clear(); state['running']=True
        runbutton.config(text='Pause / resume (F7)'); choosebutton.config(state='disabled')
        root.iconify()
        commands=list(state['commands']); start_at=state['next']; target=state['target']; source=state['path']
        def worker():
            log=None; old_clip=None; own_clip=None
            try:
                old_clip=pyperclip.paste()
                USER.SetForegroundWindow(hwnd); time.sleep(.3)
                def check():
                    if stop.is_set() or USER.GetAsyncKeyState(0x1B)&0x8000: raise InterruptedError('Stopped. Resume starts at the next unsubmitted command.')
                    if USER.GetForegroundWindow()!=hwnd: raise InterruptedError('Roblox lost focus. Stopped; progress preserved.')
                def wait(seconds):
                    until=time.monotonic()+seconds
                    while time.monotonic()<until: check(); time.sleep(min(.015,max(0,until-time.monotonic())))
                run=ROOT/'command-runs'; run.mkdir(exist_ok=True)
                logpath=run/(time.strftime('%Y%m%d-%H%M%S')+f'-{time.time_ns()%1000000}.jsonl')
                log=logpath.open('w',encoding='utf-8',buffering=1)
                for index in range(start_at,len(commands)):
                    while pause.is_set(): check(); time.sleep(.04)
                    check(); rect=W.RECT(); USER.GetClientRect(hwnd,ctypes.byref(rect))
                    x,y=target if target else (min(200,rect.right//2),rect.bottom-46)
                    if not (0<=x<rect.right and 0<=y<rect.bottom): raise RuntimeError('Saved command box is outside Roblox. Hover over the input and press F6 again.')
                    point=W.POINT(x,y); USER.ClientToScreen(hwnd,ctypes.byref(point))
                    if USER.GetAncestor(USER.WindowFromPoint(point),2)!=hwnd: raise InterruptedError('Another window covers the input box. Stopped without clicking.')
                    # Native movement plus relative packets updates Roblox's input position.
                    left=USER.GetSystemMetrics(76); top=USER.GetSystemMetrics(77)
                    width=USER.GetSystemMetrics(78); height=USER.GetSystemMetrics(79)
                    mouse_packet(0xc001,round((point.x-left)*65535/(width-1)),round((point.y-top)*65535/(height-1)))
                    wait(.025); mouse_packet(1,1,0); mouse_packet(1,-1,0); wait(.055)
                    check(); mouse_packet(2)
                    try: time.sleep(.085)
                    finally: mouse_packet(4)
                    wait(.07)
                    number,command=commands[index]
                    own_clip=command; pyperclip.copy(command)
                    check(); chord(0x41,True); wait(.025); check(); chord(0x56,True); wait(.08)
                    check(); chord(0x0d)
                    record={'index':index+1,'source_line':number,'command':command,'status':'submitted',
                            'time':time.strftime('%Y-%m-%d %H:%M:%S'),'source':source}
                    log.write(json.dumps(record)+'\n')
                    state['next']=index+1
                    events.put(('progress',f'{index+1} / {len(commands)} submitted'))
                    if index+1<len(commands): wait(delay)
                events.put(('done',f'Finished: submitted all {len(commands)} commands. Log: {logpath}'))
            except Exception as e: events.put(('done',str(e)))
            finally:
                if log: log.close()
                try:
                    if own_clip is not None and pyperclip.paste()==own_clip: pyperclip.copy(old_clip or '')
                except Exception: pass
        threading.Thread(target=worker,daemon=True).start()
    ttk.Label(root,text='RGE Command Runner',font=('Segoe UI',19,'bold')).pack(pady=(15,7))
    ttk.Label(root,text='One command per line · F6 set input location · F7 run/pause · Esc stop').pack()
    row=ttk.Frame(root); row.pack(fill='x',padx=15,pady=12)
    ttk.Entry(row,textvariable=pathvar,state='readonly').pack(side='left',fill='x',expand=True)
    choosebutton=ttk.Button(row,text='Choose TXT…',command=choose); choosebutton.pack(side='left',padx=(8,0))
    preview=tk.Text(root,height=12,wrap='none',font=('Consolas',10),state='disabled'); preview.pack(fill='both',expand=True,padx=15)
    ttk.Label(root,textvariable=targetvar).pack(pady=(7,0)); target_label()
    row=ttk.Frame(root); row.pack(pady=8)
    ttk.Label(row,text='Delay after each command (seconds):').pack(side='left')
    ttk.Entry(row,textvariable=delayvar,width=6).pack(side='left',padx=6)
    runbutton=ttk.Button(row,text='Run (F7)',command=start); runbutton.pack(side='left',padx=6)
    ttk.Button(row,text='Stop (Esc)',command=stop.set).pack(side='left')
    ttk.Label(root,textvariable=progress,font=('Segoe UI',11,'bold')).pack()
    ttk.Label(root,textvariable=status,wraplength=680).pack(padx=15,pady=(5,12))
    def hotkeys():
        registered=[]
        for ident,vk in [(6,0x75),(7,0x76)]:
            if USER.RegisterHotKey(None,ident,0x4000,vk): registered.append(ident)
            else: events.put(('status',f'F{ident} is already used by another app.'))
        msg=W.MSG()
        try:
            while USER.GetMessageW(ctypes.byref(msg),None,0,0)>0:
                if msg.message==0x312: events.put(('hotkey',int(msg.wParam)))
        finally:
            for ident in registered: USER.UnregisterHotKey(None,ident)
    def poll():
        while not events.empty():
            kind,value=events.get()
            if kind=='hotkey': calibrate() if value==6 else start(True)
            elif kind=='progress': progress.set(value)
            elif kind=='status': status.set(value)
            elif kind=='done':
                state['running']=False; runbutton.config(text='Run (F7)'); choosebutton.config(state='normal')
                status.set(value); root.deiconify()
        root.after(50,poll)
    def close():
        if state['running']: stop.set(); status.set('Stopping; close again when stopped.')
        else: root.destroy()
    root.protocol('WM_DELETE_WINDOW',close)
    default=Path(sys.argv[1]) if len(sys.argv)>1 else ROOT/'commands.txt'
    if len(sys.argv)>1 or default.exists(): load(default)
    threading.Thread(target=hotkeys,daemon=True).start(); poll(); root.mainloop()

if __name__=='__main__': main()
