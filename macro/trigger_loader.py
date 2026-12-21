"""Load grouped TXT commands into RGE trigger executable rows."""
from pathlib import Path
import sys
import ctypes, ctypes.wintypes as W
import json, queue, re, subprocess, threading, time, tkinter as tk
from tkinter import filedialog, ttk
from PIL import Image, ImageGrab, ImageOps
import pyperclip
from native import USER, mouse_packet, find_roblox
from command_runner import chord

ROOT=Path(__file__).resolve().parent
VERSION='3.6'
USER.GetClipboardSequenceNumber.restype=W.DWORD

from formats import parse_groups
from ocr import OCR

def identifier(text):
    # Windows OCR sometimes renders the underscore as a space, or O as 0.
    return re.sub('[^A-Z0-9]','',text.upper()).translate(str.maketrans({'O':'0','I':'1','L':'1'}))

def trigger_name_matches(actual, expected):
    actual,expected=identifier(actual),identifier(expected)
    if actual==expected:
        return True
    if re.fullmatch(r'MEMB[0-4]',expected):
        return actual=='MEM8'+expected[-1]
    if re.fullmatch(r'S1G[UT][0-3]',expected):
        # Windows OCR sometimes splits U into two glyphs or reads G as C.
        prefix=r'S1[GC]'
        slot=r'(?:U|1J|1U|UJ|J)' if expected[3]=='U' else 'T'
        return bool(re.fullmatch(prefix+slot+expected[-1],actual))
    return False


def words(lines): return [word for line in lines for word in line['words']]
def center_y(word): return round(word['y']+word['height']/2)

def visible_command(text):
    return re.sub(r'[\s_]','',text.lower()).replace('–','-').replace('—','-').translate(str.maketrans({'o':'0','i':'1','l':'1'}))

def command_matches(actual,expected):
    actual=visible_command(actual); expected=visible_command(expected)
    if actual==expected: return True
    if len(actual)!=len(expected): return False
    # Correct invalid hexadecimal OCR glyphs only inside known UUID spans.
    # Never equate two different valid hex digits, or change command arguments.
    chars=list(actual)
    for match in re.finditer(r'[0-9a-f]{8}(?:-[0-9a-f]{4}){3}-[0-9a-f]{12}',expected):
        corrected=actual[match.start():match.end()].translate(str.maketrans({'s':'5','z':'2','g':'6'}))
        chars[match.start():match.end()]=corrected
    return ''.join(chars)==expected

def join_ocr_fragments(first,second,expected):
    first=visible_command(first); second=visible_command(second)
    # Cropping through a glyph can damage the edge characters. Trim only
    # overlapping edges and require the reconstructed whole command to match.
    for trim_first in range(5):
        a=first[:-trim_first] if trim_first else first
        for trim_second in range(9):
            b=second[trim_second:]
            for overlap in range(min(len(a),len(b)),2,-1):
                if a[-overlap:]==b[:overlap]:
                    merged=a+b[overlap:]
                    if command_matches(merged,expected): return merged
    return None

def executable_panel(lines,left):
    found={}; add=None; header=None
    for line in lines:
        token=re.sub('[^A-Z]','',line['text'].upper())
        if token=='ADDLINE': add=round(sum(center_y(w) for w in line['words'])/len(line['words']))
        if token=='EXECUTABLE': header=round(sum(center_y(w) for w in line['words'])/len(line['words']))
        for w in line['words']:
            if w['x']<left+115 and w['y']>165 and re.fullmatch(r'\d{1,4}',w['text']):
                n=int(w['text'])
                if n>0: found[n]=center_y(w)
    return found,add,header

class TriggerNotFound(RuntimeError):
    pass


class Loader:
    def __init__(self,groups,status,stop,pause,start_group=0):
        self.groups=groups; self.status=status; self.stop=stop; self.pause=pause
        self.start_group=start_group; self.hwnd=find_roblox(); self.saved_clip=pyperclip.paste(); self.own_clip=None
        self.run=ROOT/'trigger-runs'/(time.strftime('%Y%m%d-%H%M%S')+f'-{time.time_ns()%1000000}')
        self.run.mkdir(parents=True); self.ocr=OCR(self.run)
        self.ocr.check=self.check
        self.log=(self.run/'changes.jsonl').open('w',encoding='utf-8',buffering=1)
        self.log.write(json.dumps({'status':'run-start','version':VERSION})+'\n')
        self.completed=0
        self.skipped=0
        self.panel_cache=None
        self.created_rows=set()
    def check(self):
        if self.stop.is_set() or USER.GetAsyncKeyState(0x1b)&0x8000: raise InterruptedError('Stopped. Partial edits and backups are saved.')
        if USER.GetForegroundWindow()!=self.hwnd: raise InterruptedError('Roblox lost focus; stopped with progress saved.')
    def wait(self,seconds):
        until=time.monotonic()+seconds
        while time.monotonic()<until: self.check(); time.sleep(min(.02,max(0,until-time.monotonic())))
    def screenshot(self):
        self.check(); return ImageGrab.grab(bbox=(0,0,1920,1080))
    def click(self,x,y,double=False):
        self.check(); point=W.POINT(round(x),round(y))
        if USER.GetAncestor(USER.WindowFromPoint(point),2)!=self.hwnd: raise InterruptedError('Another window covers the target. No click was sent.')
        mouse_packet(0x8001,round(x*65535/1919),round(y*65535/1079)); self.wait(.025)
        mouse_packet(1,1,0); mouse_packet(1,-1,0); self.wait(.07)
        for i in range(2 if double else 1):
            self.check(); mouse_packet(2)
            try: time.sleep(.075)
            finally: mouse_packet(4)
            self.wait(.07)
    def keys(self,vk,ctrl=False): self.check(); chord(vk,ctrl)
    def scroll(self,x,y,amount):
        self.panel_cache=None
        self.check(); mouse_packet(0x8001,round(x*65535/1919),round(y*65535/1079)); self.wait(.025)
        mouse_packet(1,1,0); mouse_packet(1,-1,0); self.wait(.06)
        self.check(); mouse_packet(0x800,data=(amount*120)&0xffffffff); self.wait(.18)
    def clipboard(self,text): self.own_clip=text; pyperclip.copy(text)
    def park_mouse(self,box):
        self.check()
        # Only move if the cursor covers this row. Park one row above, where
        # the previous line has already been checked (or the section header is).
        point=W.POINT(); USER.GetCursorPos(ctypes.byref(point))
        def clear(): return not (box[0]-4<=point.x<=box[2]+4 and box[1]-5<=point.y<=box[3]+5)
        if clear(): return
        x=min(max(point.x,box[0]+10),box[2]-10); y=box[1]-13
        for attempt in range(3):
            mouse_packet(1,x-point.x,y-point.y)
            self.wait(.025)
            mouse_packet(0x8001,round(x*65535/1919),round(y*65535/1079))
            self.wait(.015); mouse_packet(1,1,0); mouse_packet(1,-1,0)
            self.wait(.055)
            USER.GetCursorPos(ctypes.byref(point))
            if clear():
                self.log.write(json.dumps({'status':'pointer-parked','x':point.x,'y':point.y})+'\n')
                return
        raise RuntimeError('Pointer did not move clear of the executable text; stopped before verification.')
    def copy_editable_text(self,allow_empty=False):
        for attempt in range(3):
            self.keys(0x41,True)
            sentinel=f'RGE-EXACT-READ-{time.time_ns()}'
            self.clipboard(sentinel)
            sequence=USER.GetClipboardSequenceNumber()
            self.keys(0x43,True)
            deadline=time.monotonic()+.35
            while time.monotonic()<deadline:
                self.check()
                if USER.GetClipboardSequenceNumber()!=sequence:
                    value=pyperclip.paste()
                    if value!=sentinel:
                        self.own_clip=value
                        return value
                self.wait(.015)
            if allow_empty: return ''
        raise RuntimeError('Roblox did not copy the selected field. No OCR guess or replacement was made.')
    def open_and_read(self,x,y,allow_empty=False):
        self.click(x,y,True); self.wait(.045)
        return self.copy_editable_text(allow_empty)
    def panel(self):
        if self.panel_cache is None:
            self.panel_cache=executable_panel(self.ocr.read(self.screenshot(),(self.left,165,1920,self.bottom)),self.left)
        return self.panel_cache
    def selected_name(self,name):
        image=self.screenshot()
        box=(round((self.left+1920)/2),190,1920,216)
        reads=[]
        matched=False
        for scale in (2,3,4):
            lines=self.ocr.read(image,box,scale=scale)
            reads.extend(line['text'] for line in lines)
            for line in lines:
                if trigger_name_matches(line['text'],name):
                    matched=True
                    break
            if matched: break
        self.log.write(json.dumps({'status':'selected-name-read','expected':name,
                                  'actual':reads,'matched':matched})+'\n')
        return matched
    def wait_for_name(self,name):
        for attempt in range(5):
            self.wait(.20 if attempt==0 else .30)
            if self.selected_name(name): return True
        return False
    def select_trigger(self,name):
        self.created_rows=set()
        self.status(f'Finding trigger {name}…')
        self.scroll(180,400,100)
        # Search down, then back up. Each scroll is followed by a settled fresh
        # read so a late-loaded name cannot be skipped using stale coordinates.
        scanned=[]
        for direction, scale in ((-4, 2), (4, 3), (-1, 4), (1, 3)):
            repeated=0; previous=None
            for page in range(100):
                self.wait(.20)
                lines=self.ocr.read(self.screenshot(),(32,215,230,self.bottom-7),scale=scale)
                matches=[line for line in lines if trigger_name_matches(line['text'],name)]
                scanned.extend(line['text'] for line in lines)
                if len(matches)>1: raise RuntimeError(f'Ambiguous trigger list matches for {name}.')
                if matches:
                    y=round(sum(center_y(w) for w in matches[0]['words'])/len(matches[0]['words']))
                    self.click(min(170,self.list_right-30),y); self.wait(.30)
                    self.scroll(self.left+260,330,100)
                    if not self.wait_for_name(name):
                        raise RuntimeError(f'Trigger {name} did not finish loading or the selected name did not match. No rows were edited.')
                    self.screenshot().save(self.run/f'{name}-before.png')
                    return
                signature=tuple(identifier(line['text']) for line in lines)
                repeated=repeated+1 if signature==previous else 0; previous=signature
                if repeated>=3: break
                self.scroll(180,400,direction)
        self.log.write(json.dumps({'status':'trigger-search-exhausted','trigger':name,
                                   'ocr_names':list(dict.fromkeys(scanned))})+'\n')
        raise TriggerNotFound(f'Trigger {name} was not found. No new trigger was created.')
    def find_slot(self,number):
        # Read the executable numbers, adding only when the current last line is
        # positively identified. Never infer an empty table from failed OCR.
        previous=None; repeats=0
        for attempt in range(150):
            self.check(); rows,add,header=self.panel()
            if number in rows:
                y=rows[number]
                if y>self.bottom-70:
                    self.scroll(self.left+280,min(self.bottom-65,620),-3)
                    continue
                if y<195:
                    self.scroll(self.left+280,330,3)
                    continue
                return y
            last=max(rows,default=0)
            empty=not rows and add is not None and header is not None and 10<add-header<45
            if add is not None and (last==number-1 or (number==1 and empty)):
                self.click(self.left+(1920-self.left)/2,add); self.wait(.12)
                self.panel_cache=None
                self.created_rows.add(number)
                # The newly appended row takes the Add Line button's former
                # position. It may be blank, so row-number OCR is authoritative.
                continue
            signature=(tuple(rows.items()),add,header)
            repeats=repeats+1 if previous==signature else 0; previous=signature
            if repeats>=3: raise RuntimeError(f'Could not locate executable line {number}; stopped instead of editing another line.')
            direction=4 if rows and min(rows)>number else -4
            self.scroll(self.left+280,min(self.bottom-65,620),direction)
        raise RuntimeError(f'Timed out locating executable line {number}.')
    def write_line(self,name,number,command):
        for attempt in range(1,4):
            self.check()
            try:
                self.write_line_once(name,number,command)
                return
            except InterruptedError:
                raise
            except Exception as exc:
                self.log.write(json.dumps({'status':'line-attempt-failed','trigger':name,
                    'line':number,'attempt':attempt,'error':str(exc)})+'\n')
                if attempt==3: raise RuntimeError(f'{name} line {number} failed after 3 attempts: {exc}') from exc
                self.status(f'{name} line {number}: retrying ({attempt+1}/3)…')
                # Do not submit a failed paste. Recalculate the row and read it
                # first next time; a previously successful save will be skipped.
                self.panel_cache=None
                self.wait(.25*attempt)
    def write_line_once(self,name,number,command):
        y=self.find_slot(number); x=self.left+(1920-self.left)*.65
        box=(self.left+120,max(165,y-13),1919,min(self.bottom,y+13))
        self.park_mouse(box)
        backup=f'{name}-line-{number:03}-before.png'
        before_image=self.screenshot().crop(box)
        blank_before=sum(1 for value in before_image.convert('L').tobytes() if value>120)<8
        before_image.save(self.run/backup)
        actual=self.open_and_read(x,y,allow_empty=number in self.created_rows or blank_before)
        self.log.write(json.dumps({'trigger':name,'line':number,'actual':actual,'expected':command,'status':'exact-pre-edit-read'})+'\n')
        if actual.strip()==command.strip():
            self.keys(0x0d)
            self.log.write(json.dumps({'trigger':name,'line':number,'command':command,'actual':actual,'status':'already-correct-skipped'})+'\n')
            self.completed+=1; self.skipped+=1
            return
        self.log.write(json.dumps({'trigger':name,'line':number,'before':actual,'before_screenshot':backup,'after':command,'status':'before-edit'})+'\n')
        self.keys(0x41,True); self.clipboard(command); self.wait(.025); self.keys(0x56,True); self.wait(.18)
        entered=self.copy_editable_text()
        if entered!=command:
            self.log.write(json.dumps({'status':'pasted-text-mismatch','trigger':name,'line':number,'actual':entered,'expected':command})+'\n')
            raise RuntimeError(f'{name} line {number}: pasted text did not match. Stopped before submitting it.')
        self.keys(0x0d); self.wait(.10)
        # Read the committed field itself. Glyph recognition and cursor hover
        # cannot alter this comparison; UUIDs and trigger identifiers are exact.
        stored=self.open_and_read(x,y)
        self.keys(0x0d)
        if stored.strip()!=command.strip():
            self.screenshot().save(self.run/f'{name}-line-{number:03}-verification-failed.png')
            raise RuntimeError(f'{name} line {number} did not verify. Stopped; see the change log.')
        self.log.write(json.dumps({'trigger':name,'line':number,'command':command,'actual':stored,'status':'exactly-verified'})+'\n')
        self.completed+=1
    def recover_missing_trigger(self,group):
        return False

    def execute(self,group_done,test_only=False):
        try:
            rect=W.RECT(); USER.GetClientRect(self.hwnd,ctypes.byref(rect))
            origin=W.POINT(0,0); USER.ClientToScreen(self.hwnd,ctypes.byref(origin))
            if (rect.right,rect.bottom,origin.x,origin.y)!=(1920,1080,0,0): raise RuntimeError('Use Roblox full-screen at 1920×1080 on the primary monitor.')
            initial=self.screenshot()
            prop=self.ocr.anchor(initial,(960,135,1900,170),'PROPERTIES'); self.left=prop[0]-9
            tab=self.ocr.anchor(initial,(0,400,90,1040),'WORLD'); self.bottom=tab[1]-9
            # The supplied editor uses a 359-pixel left dock; derive its edge
            # from the contiguous header background, rather than trigger order.
            self.list_right=359
            for _ in range(3):
                self.click(315,self.bottom+17); self.wait(.30)
                header=self.ocr.read(self.screenshot(),(0,130,140,165),scale=3)
                if any(identifier(line['text'])=='TR1GGERS' for line in header):
                    break
            else:
                raise RuntimeError('Could not open the Triggers tab. No rows were edited.')
            total=sum(len(g['commands']) for g in self.groups[self.start_group:])
            for gi,group in enumerate(self.groups[self.start_group:],self.start_group):
                try:
                    self.select_trigger(group['name'])
                except TriggerNotFound:
                    if test_only or not self.recover_missing_trigger(group):
                        raise
                    group_done(gi+1)
                    continue
                if test_only:
                    rows,_,_=self.panel()
                    if 1 not in rows: raise RuntimeError('Exact-read test requires an existing executable line 1; no line was added.')
                    actual=self.open_and_read(self.left+(1920-self.left)*.65,rows[1])
                    self.keys(0x0d)
                    self.log.write(json.dumps({'status':'exact-read-test','trigger':group['name'],'line':1,'actual':actual})+'\n')
                    if actual.strip()!=group['commands'][0].strip(): raise RuntimeError(f'Exact read succeeded, but the existing first line differs from the file: {actual}')
                    return f'Exact-read test passed. Existing line copied byte-for-byte; no replacement pasted. Log: {self.run}'
                for number,command in enumerate(group['commands'],1):
                    while self.pause.is_set(): self.check(); time.sleep(.04)
                    self.status(f"{group['name']} · line {number}/{len(group['commands'])} · {self.completed}/{total} verified")
                    self.write_line(group['name'],number,command)
                group_done(gi+1)
            return f'Finished: {self.completed} lines checked; {self.skipped} already correct and skipped. Backups: {self.run}'
        except Exception as exc:
            self.log.write(json.dumps({'status':'stopped','error':str(exc),'version':VERSION})+'\n')
            try: self.screenshot().save(self.run/'stopped.png')
            except Exception: pass
            raise
        finally:
            self.log.close(); self.ocr.close()
            try:
                if self.own_clip is not None and pyperclip.paste()==self.own_clip: pyperclip.copy(self.saved_clip)
            except Exception: pass

def main():
    root=tk.Tk(); root.title(f'RGE Trigger Loader v{VERSION}'); root.geometry('740x510')
    events=queue.Queue(); stop=threading.Event(); pause=threading.Event()
    state={'groups':[],'running':False,'next_group':0}
    pathvar=tk.StringVar(); status=tk.StringVar(value='Choose a grouped TXT file. Focus Roblox and press F9 to start.')
    summary=tk.StringVar()
    def load(path):
        if state['running']: return
        try: groups=parse_groups(path)
        except Exception as e: status.set(str(e)); return
        state.update(groups=groups,next_group=0); pathvar.set(str(path))
        summary.set(f"{len(groups)} triggers · {sum(len(g['commands']) for g in groups)} executable lines")
        preview.config(state='normal'); preview.delete('1.0','end')
        for group in groups: preview.insert('end',f"{group['name']} — {len(group['commands'])} lines\n")
        preview.config(state='disabled'); status.set('Ready. Focus Roblox RGE and press F9. Esc stops.')
    def choose():
        path=filedialog.askopenfilename(filetypes=[('Text files','*.txt')])
        if path: load(path)
    def start(hotkey=False,test_only=False):
        if state['running']:
            if pause.is_set(): pause.clear(); status.set('Resuming…')
            else: pause.set(); status.set('Pausing at a line boundary. F9 resumes; Esc stops.')
            return
        if not state['groups']: status.set('Choose a grouped TXT file first.'); return
        if state['next_group']>=len(state['groups']): status.set('All groups are done. Choose a file again to reset.'); return
        try:
            hwnd=find_roblox()
            if hotkey and USER.GetForegroundWindow()!=hwnd: raise RuntimeError('Focus Roblox RGE first, then press F9.')
        except Exception as e: status.set(str(e)); return
        state['running']=True; stop.clear(); pause.clear(); choose_button.config(state='disabled'); run_button.config(text='Pause / resume (F9)')
        root.iconify()
        def worker():
            try:
                USER.SetForegroundWindow(hwnd); time.sleep(.25)
                loader=Loader(state['groups'],lambda s:events.put(('status',s)),stop,pause,state['next_group'])
                result=loader.execute(lambda n:events.put(('group_done',n)),test_only=test_only)
                events.put(('done',result))
            except Exception as e: events.put(('done',str(e)))
        threading.Thread(target=worker,daemon=True).start()
    ttk.Label(root,text=f'RGE Trigger Loader v{VERSION}',font=('Segoe UI',20,'bold')).pack(pady=(18,8))
    ttk.Label(root,text='Exact clipboard reads → skip correct lines → replace and verify saved text').pack()
    row=ttk.Frame(root); row.pack(fill='x',padx=15,pady=12)
    ttk.Entry(row,textvariable=pathvar,state='readonly').pack(side='left',fill='x',expand=True)
    choose_button=ttk.Button(row,text='Choose TXT…',command=choose); choose_button.pack(side='left',padx=(8,0))
    ttk.Label(root,textvariable=summary,font=('Segoe UI',11,'bold')).pack(pady=(0,8))
    preview=tk.Text(root,height=13,wrap='none',state='disabled',font=('Consolas',11)); preview.pack(fill='both',expand=True,padx=15)
    row=ttk.Frame(root); row.pack(pady=12)
    run_button=ttk.Button(row,text='Run (F9)',command=start); run_button.pack(side='left',padx=6)
    ttk.Button(row,text='Test exact read (F10)',command=lambda:start(test_only=True)).pack(side='left',padx=6)
    ttk.Button(row,text='Stop (Esc)',command=stop.set).pack(side='left',padx=6)
    ttk.Label(root,textvariable=status,wraplength=700).pack(padx=15,pady=(0,15))
    def listener():
        registered=[]
        for ident,vk in [(9,0x78),(10,0x79)]:
            if USER.RegisterHotKey(None,ident,0x4000,vk): registered.append(ident)
            else: events.put(('status',f'F{ident} is in use by another app. Its button still works.'))
        msg=W.MSG()
        try:
            while USER.GetMessageW(ctypes.byref(msg),None,0,0)>0:
                if msg.message==0x312: events.put(('hotkey',int(msg.wParam)))
        finally:
            for ident in registered: USER.UnregisterHotKey(None,ident)
    def watch_stop():
        while True:
            if state['running'] and USER.GetAsyncKeyState(0x1b)&0x8000: stop.set()
            time.sleep(.01)
    def poll():
        while not events.empty():
            kind,value=events.get()
            if kind=='hotkey': start(True,test_only=value==10)
            elif kind=='status': status.set(value)
            elif kind=='group_done': state['next_group']=value
            elif kind=='done':
                state['running']=False; choose_button.config(state='normal'); run_button.config(text='Run (F9)')
                status.set(value); root.deiconify()
        root.after(60,poll)
    def close():
        if state['running']: stop.set(); status.set('Stopping. Close again once stopped.')
        else: root.destroy()
    root.protocol('WM_DELETE_WINDOW',close)
    default=Path(sys.argv[1]) if len(sys.argv)>1 else ROOT/'trigger-commands.txt'
    if len(sys.argv)>1 or default.exists(): load(default)
    threading.Thread(target=listener,daemon=True).start()
    threading.Thread(target=watch_stop,daemon=True).start(); poll(); root.mainloop()

if __name__=='__main__': main()
