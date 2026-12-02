# Windows GUI launcher: no console, including OCR child processes.
import os, sys, subprocess
from pathlib import Path
if __name__ == '__main__' and os.name == 'nt' and not getattr(sys, 'frozen', False) and Path(sys.executable).name.lower() != 'pythonw.exe':
    gui = Path(sys.executable).with_name('pythonw.exe')
    if gui.exists():
        subprocess.Popen([str(gui), str(Path(__file__).resolve()), *sys.argv[1:]], creationflags=subprocess.CREATE_NO_WINDOW)
        raise SystemExit(0)
if os.name == 'nt':
    import ctypes
    hwnd = ctypes.windll.kernel32.GetConsoleWindow()
    if hwnd:
        ctypes.windll.kernel32.FreeConsole()
    if sys.stderr is None:
        sys.stderr = open(Path(sys.executable if getattr(sys, 'frozen', False) else __file__).with_name('neutron_errors.log'), 'a', encoding='utf-8')
    if sys.stdout is None:
        sys.stdout = sys.stderr
import tkinter as tk
from tkinter import ttk
from pathlib import Path
import re, difflib
from PIL import ImageGrab, ImageOps, Image
import pytesseract
if os.name == 'nt':
    _ocr_args = pytesseract.pytesseract.subprocess_args
    def _quiet_ocr_args(*args, **kwargs):
        options = _ocr_args(*args, **kwargs)
        options['creationflags'] = options.get('creationflags', 0) | subprocess.CREATE_NO_WINDOW
        return options
    pytesseract.pytesseract.subprocess_args = _quiet_ocr_args
exe=Path(r"C:\Program Files\Tesseract-OCR\tesseract.exe")
if exe.exists(): pytesseract.pytesseract.tesseract_cmd=str(exe)
NAMES=['Giant Golem','Karus Dispatched Knight','Karus Grudge Knight','Grudge Knight']
def norm(s): return re.sub('[^a-z0-9]','',s.lower())
def match(s):
    text=norm(s)
    if 'elmorad' in text or 'human' in text: return '?'
    scores=sorted(((difflib.SequenceMatcher(None,text,norm(n)).ratio(),n) for n in NAMES),reverse=True)
    score,n=scores[0]
    if score<.78 or score-scores[1][0]<.07: return '?'
    if n.startswith('Karus') and not text.startswith('karus'): return '?'
    return n

def estimate(values):
    vals=[float(v) for v in values if 1<=v<=86400]
    if not vals: return None,0,0,None
    med=statistics.median(vals)
    good=[v for v in vals if abs(v-med)<=max(3,med*.05)]
    center=statistics.median(good) if good else None
    spread=max(abs(v-center) for v in good) if good else None
    return (center if len(good)>=3 and len(good)/len(vals)>=.75 else None),len(good),len(vals),spread

def mask(im,kind):
    out=Image.new('L',im.size,255)
    out.putdata([0 if ((g>65 and g>r*1.25 and g>b*1.25) if kind=='green' else (min(r,g,b)>135 and max(r,g,b)-min(r,g,b)<85)) else 255 for r,g,b in im.convert('RGB').getdata()])
    return ImageOps.expand(out.resize((out.width*4,out.height*4),Image.Resampling.NEAREST),border=12,fill=255)
def ocr(im,psm): return pytesseract.image_to_string(im,lang='eng',config=f'--psm {psm}',timeout=5).strip()
def bar_value(im,cfg):
    a,b,c,d=cfg['regions']['hedef_adi_ve_can']; w=c-a; h=d-b
    bar=im.crop((a+round(w*.14),b+round(h*.46),a+round(w*.83),b+round(h*.65))).convert('RGB')
    return sum(r>75 and r>g*1.55 and r>bl*1.4 for r,g,bl in bar.getdata())/(bar.width*bar.height)

def analyze(im,cfg):
    a,b,c,d=cfg['regions']['hedef_adi_ve_can']; w=c-a; h=d-b
    namebox=im.crop((a,b,c,b+round(h*.35)))
    raw=ocr(mask(namebox,'green'),7); name=match(raw)
    bar=im.crop((a+round(w*.14),b+round(h*.46),a+round(w*.83),b+round(h*.65))).convert('RGB')
    red=sum(r>75 and r>g*1.55 and r>bl*1.4 for r,g,bl in bar.getdata())/(bar.width*bar.height)
    a,b,c,d=cfg['regions']['karakter_koordinati']; h=d-b
    coordraw=ocr(mask(im.crop((a,b+round(h*.23),c,b+round(h*.63))),'white'),7)
    coord=re.search(r'(?<![A-Za-z0-9])([0-9BSOIlbsoil]{1,4})\s*[,.:]\s*([0-9BSOIlbsoil]{1,4})\s*$',coordraw)
    if coord: coord=tuple(x.strip().translate(str.maketrans({'B':'8','b':'8','S':'5','s':'5','O':'0','o':'0','I':'1','i':'1','l':'1'})) for x in coord.groups())
    a,b,c,d=cfg['regions']['hasar_mesajlari']; h=d-b
    log=im.crop((a+10,b,c-20,d-round(h*.12))).convert('L'); log=ImageOps.invert(ImageOps.autocontrast(log)).resize((log.width*3,log.height*3))
    text=ocr(log,6)
    return raw,name,red,coordraw,coord,text


import time, threading, queue, sqlite3, statistics, csv, ctypes
try: import winsound
except ImportError: winsound=None
from tkinter import messagebox, simpledialog
import math, json
BASE=Path(sys.executable if getattr(sys, "frozen", False) else __file__).resolve().parent
CFG={"resolution":[1366,768],"regions":{"hedef_adi_ve_can":[539,3,816,80],"karakter_koordinati":[7,65,262,107],"hasar_mesajlari":[925,540,1365,714]}}
BG='#091321'; GOLD='#49dfff'; GREEN='#65d9aa'
UPDATE_SCRIPT="$ErrorActionPreference='Stop'\nGet-ChildItem Env: | Where-Object { $_.Name -like '_PYI_*' -or $_.Name -eq '_MEIPASS2' } | ForEach-Object { Remove-Item -LiteralPath ('Env:' + $_.Name) }\n$env:PYINSTALLER_RESET_ENVIRONMENT='1'\n$d=$env:NEUTRON_UPDATE_DIR; $exe=$env:NEUTRON_UPDATE_EXE; $base=Split-Path -Parent $exe\n$log=Join-Path $base 'neutron_update.log'; $new=Join-Path $d 'new.exe'; $bak=Join-Path $d 'previous.exe'; $changed=$false\ntry {\n  Wait-Process -Id ([int]$env:NEUTRON_UPDATE_PID) -Timeout 60 -ErrorAction SilentlyContinue\n  if ((Get-FileHash -LiteralPath $new -Algorithm SHA256).Hash -ne $env:NEUTRON_UPDATE_HASH) {throw 'Hash mismatch'}\n  $copied=$false\n  for($i=0;$i -lt 60;$i++){try {Copy-Item -LiteralPath $exe -Destination $bak -Force; $f=[IO.File]::Open($exe,'Open','ReadWrite','None'); $f.Close(); $copied=$true; break} catch {Start-Sleep -Seconds 1}}\n  if(!$copied){throw 'EXE still locked'}\n  foreach($name in @('neutron_learning_v14.sqlite3','neutron_learning_v14.sqlite3-wal','neutron_learning_v14.sqlite3-shm')) { $p=Join-Path $base $name; if(Test-Path -LiteralPath $p){Copy-Item -LiteralPath $p -Destination (Join-Path $d $name)} }\n  [IO.File]::Replace($new,$exe,(Join-Path $d 'replace-backup.exe')); $changed=$true\n  Start-Process -FilePath $exe -WorkingDirectory $base\n  Add-Content -LiteralPath $log -Value 'Update installed; backup retained.'\n} catch {\n  Add-Content -LiteralPath $log -Value $_.ToString()\n  if($changed -and (Test-Path -LiteralPath $bak)){Copy-Item -LiteralPath $bak -Destination $exe -Force}\n  try {Start-Process -FilePath $exe -WorkingDirectory $base} catch {Add-Content -LiteralPath $log -Value $_.ToString()}\n}\n"
class Radar:
    def __init__(self,root):
        self.root=root; root.title('Neutron Intelligence OVERDRIVE V28'); root.geometry('850x740'); root.configure(bg=BG)
        self.db=sqlite3.connect(BASE/'neutron_learning_v14.sqlite3')
        self.db.executescript('CREATE TABLE IF NOT EXISTS scans (ts REAL, session TEXT, zone TEXT, name TEXT, x INTEGER,y INTEGER,bar REAL,raw TEXT,coordraw TEXT,chat TEXT); CREATE TABLE IF NOT EXISTS events(ts REAL, session TEXT,zone TEXT,point INTEGER,kind TEXT,detail TEXT); CREATE TABLE IF NOT EXISTS points(id INTEGER PRIMARY KEY,zone TEXT,name TEXT,x INTEGER,y INTEGER); CREATE TABLE IF NOT EXISTS samples(point INTEGER,ts REAL,seconds REAL); CREATE TABLE IF NOT EXISTS timers(point INTEGER PRIMARY KEY,death REAL,duration REAL);')
        self.muted=False; self.voice_proc=None; self.voice=queue.Queue(maxsize=64); threading.Thread(target=self.speak,daemon=True).start(); self.q=queue.Queue(); self.map_hits=[]; self.last_rows=None; self.refresh_at=0; self.stop=threading.Event(); self.worker=None; self.session=''; self.zone=tk.StringVar(value='GG SLOT'); self.status=tk.StringVar(value='Hazır • F8'); self.last={}; self.alerted=set(); self.down=False
        root.overrideredirect(False); root.geometry(f'{min(1050,root.winfo_screenwidth()-60)}x{min(650,root.winfo_screenheight()-100)}+30+20'); root.minsize(780,540); root.configure(highlightbackground='#285d78',highlightthickness=1)
        top=tk.Frame(root,bg='#060c16',height=40); top.pack(fill='x'); top.pack_propagate(False)
        title=tk.Label(top,text='  NEUTRON   /   OVERDRIVE 28',bg='#060c16',fg='#eeeeee',font=('Segoe UI',12,'bold')); title.pack(side='left')
        def start_drag(e): self.main_drag=(e.x_root-root.winfo_x(),e.y_root-root.winfo_y())
        def move_drag(e): root.geometry(f'+{e.x_root-self.main_drag[0]}+{e.y_root-self.main_drag[1]}')
        for w in (top,title): w.bind('<Button-1>',start_drag); w.bind('<B1-Motion>',move_drag)
        def button(parent,text,cmd):
            return tk.Button(parent,text=text,command=cmd,bg='#14283b',fg='#eeeeee',activebackground='#17617b',activeforeground='white',relief='flat',bd=0,font=('Segoe UI',10),padx=12,pady=7,cursor='hand2')
        # Native title bar supplies window controls.
        # Native window manager keeps the taskbar entry and restores reliably.
        self.update_notice=tk.StringVar(value=''); tk.Label(top,textvariable=self.update_notice,bg='#060c16',fg=GREEN).pack(side='right',padx=12)
        body=tk.Frame(root,bg=BG); body.pack(fill='both',expand=True)
        side=tk.Frame(body,bg='#060c16',width=150); side.pack(side='left',fill='y'); side.pack_propagate(False)
        tk.Label(side,text='◉',font=('Segoe UI',38),fg=GOLD,bg='#060c16').pack(pady=(8,0)); tk.Label(side,text='NEUTRON',fg='white',bg='#060c16',font=('Segoe UI',13,'bold')).pack(pady=(0,8))
        main=tk.Frame(body,bg=BG); main.pack(side='left',fill='both',expand=True,padx=18,pady=12)
        pages={k:tk.Frame(main,bg=BG) for k in ('radar','regions','settings')}
        def show(k):
            for f in pages.values(): f.pack_forget()
            pages[k].pack(fill='both',expand=True)
        for label,key in [('◉  Radar','radar'),('▦  Bölgeler','regions'),('⚙  Ayarlar','settings')]: button(side,label,lambda k=key:show(k)).pack(fill='x',padx=8,pady=2)
        button(side,'HUD göster/gizle',self.toggle_hud).pack(fill='x',padx=8,pady=2)
        button(side,'Güncellemeler',self.update_center).pack(fill='x',padx=8,pady=2)
        button(side,'Öğrenme merkezi',self.learning_center).pack(fill='x',padx=8,pady=2)
        button(side,'Analiz merkezi',self.analytics).pack(fill='x',padx=8,pady=2)
        button(side,'Verileri aktar',self.export).pack(fill='x',padx=8,pady=2)
        tk.Label(side,text='CARNAC\nOVERDRIVE 28',bg='#060c16',fg='#777b85',font=('Segoe UI',10)).pack(side='bottom',pady=20)
        home=pages['radar']; tk.Label(home,text='RADAR KONTROL MERKEZİ',bg=BG,fg='white',font=('Segoe UI',19,'bold')).pack(anchor='w')
        tk.Label(home,textvariable=self.status,bg=BG,fg=GREEN).pack(pady=8)
        dial=tk.Canvas(home,width=640,height=400,bg=BG,highlightthickness=0); dial.pack(fill='both',expand=True)
        self.dial=dial
        self.btn=tk.Button(dial,text='TARAMAYI BAŞLAT',command=self.toggle,bg='#12364a',fg='white',activebackground='#17617b',activeforeground='white',relief='flat',font=('Segoe UI',13,'bold'),cursor='hand2')
        self.dial_button=dial.create_window(320,200,window=self.btn,state='hidden')
        dial.bind('<Motion>',self.core_hover)
        dial.bind('<Leave>',lambda e:setattr(self,'hover',False))
        dial.bind('<Button-1>',self.core_click)
        self.animation_start=time.monotonic(); self.burst=self.animation_start; self.hover=False; self.last_fx=0; self.fx_label='SİSTEM BAŞLATILIYOR'
        self.btn.bind('<Enter>',lambda e:setattr(self,'hover',True)); self.btn.bind('<Leave>',lambda e:setattr(self,'hover',False))
        self.effects=tk.BooleanVar(value=True)
        self.fx_seen=None
        self.animation_job=root.after(40,self.animate)
        self.info=tk.StringVar(); tk.Label(home,textvariable=self.info,bg=BG,fg='#aeb4bf',wraplength=700).pack(pady=10)
        reg=pages['regions']; tk.Label(reg,text='BÖLGE TAKİBİ',bg=BG,fg='white',font=('Segoe UI',19,'bold')).pack(anchor='w')
        self.map=tk.Canvas(reg,height=180,bg='#10151b',highlightthickness=0); self.map.pack(fill='x',pady=5); self.map.bind('<Button-1>',self.map_select); self.map_hits=[]
        style=ttk.Style(root); style.theme_use('clam'); style.configure('Treeview',background='#22242a',fieldbackground='#22242a',foreground='white',rowheight=28); style.configure('Treeview.Heading',background='#34363d',foreground='white')
        self.tree=ttk.Treeview(reg,columns=('mob','xy','n','avg','next'),show='headings',height=7)
        for c,t,w in [('mob','Yaratık',190),('xy','Konum',100),('n','Ölçüm',65),('avg','Süre',90),('next','Kalan',120)]: self.tree.heading(c,text=t); self.tree.column(c,width=w,anchor='center')
        tools=tk.Frame(reg,bg=BG); tools.pack(side='bottom',fill='x',pady=8)
        self.tree.pack(fill='both',expand=True)
        for text,cmd in [('Bölge ekle',self.add_point),('Kesildi',self.manual_death),('Yeniden görüldü',self.manual_spawn),('Süre ayarla',self.set_duration),('İptal',self.cancel_timer),('Adayı onayla',self.confirm_candidate)]: b=button(tools,text,cmd); b.configure(padx=5,font=('Segoe UI',9)); b.pack(side='left',padx=2)
        settings=pages['settings']; tk.Label(settings,text='AYARLAR',bg=BG,fg='white',font=('Segoe UI',19,'bold')).pack(anchor='w',pady=12)
        tk.Label(settings,text='Takip bölgesi',bg=BG,fg='white').pack(anchor='w'); self.entry=ttk.Combobox(settings,textvariable=self.zone,values=('BOWL','GG SLOT'),state='readonly'); self.entry.pack(anchor='w',pady=8)
        button(settings,'Veritabanı yedekle',self.backup_db).pack(anchor='w',pady=4)
        button(settings,'Sesi aç / kapat (F10)',self.mute).pack(anchor='w',pady=8)
        tk.Checkbutton(settings,text='Sinematik efektler',variable=self.effects,bg=BG,fg='white',selectcolor='#14283b',activebackground=BG,activeforeground='white').pack(anchor='w')
        button(settings,'Türkçe ses testi',lambda:self.enqueue_voice('Neutron sistemi hazır. On saniye kaldı.',time.time()+10)).pack(anchor='w',pady=8)
        tk.Label(settings,text='Türkçe ses yoksa İngilizce konuşmak yerine uyarı sesi çalar.\nGG: 300 saniye deneme süresi. Bowl: doğrulanmış veya manuel süre.',bg=BG,fg='#aeb4bf',justify='left').pack(anchor='w',pady=10)
        show('radar')
        self.db.execute('CREATE TABLE IF NOT EXISTS durations(point INTEGER PRIMARY KEY, seconds REAL)'); self.db.executescript('CREATE INDEX IF NOT EXISTS idx_scans_zone ON scans(zone); CREATE INDEX IF NOT EXISTS idx_events_point_kind ON events(point,kind); CREATE INDEX IF NOT EXISTS idx_samples_point ON samples(point); CREATE INDEX IF NOT EXISTS idx_points_zone_name ON points(zone,name);'); self.db.commit(); self.backup_db(silent=True)
        self.hud=tk.Toplevel(root); self.hud.overrideredirect(True); self.hud.attributes('-topmost',True); self.hud.attributes('-alpha',.88); self.hud.configure(bg=BG); self.hud.geometry(f'300x300+{max(0,root.winfo_screenwidth()-310)}+115'); self.hud_visible=True; self.f9=False; self.f10=False
        self.hud.geometry(f'330x392+{max(0,root.winfo_screenwidth()-340)}+115')
        self.hud.attributes('-alpha',.95)
        self.hud_canvas=tk.Canvas(self.hud,bg='#08121e',highlightthickness=0,width=330,height=392)
        self.hud_canvas.pack(fill='both',expand=True)
        self.hud_canvas.bind('<Button-1>',self.drag_start); self.hud_canvas.bind('<B1-Motion>',self.drag_move)
        self.hud_status=tk.Label(self.hud,text='F10 • Ses',bg=BG,fg=GOLD)
        root.protocol('WM_DELETE_WINDOW',self.close); root.after(200,self.poll); root.after(1500,self.check_startup)
    def core_hover(self,e):
        w,h=self.dial.winfo_width(),self.dial.winfo_height(); scale=min(w/640,h/400)
        self.hover=math.hypot(e.x-w/2,e.y-h/2)<=85*scale
        self.dial.configure(cursor='hand2' if self.hover else '')
    def core_click(self,e):
        self.core_hover(e)
        if self.hover: self.toggle()
    def draw_hud(self,data,now):
        if not self.hud_visible: return
        c=self.hud_canvas; c.delete('all'); c.create_rectangle(2,2,328,390,outline='#24465e')
        for x,y,dx,dy in [(5,5,1,1),(325,5,-1,1),(5,387,1,-1),(325,387,-1,-1)]:
            c.create_line(x,y+dy*15,x,y,x+dx*20,y,fill='#52dfff',width=2)
        c.create_text(16,18,text='NEUTRON  /  TAKTİK',anchor='w',fill='#c7f5ff',font=('Segoe UI',12,'bold'))
        c.create_text(16,38,text=self.zone.get()+'  •  TAKİP PANELİ',anchor='w',fill='#7898ae',font=('Segoe UI',9))
        c.create_oval(302,16,310,24,fill='#65d9aa' if self.worker and self.worker.is_alive() else '#60788b',outline='')
        for i in range(5):
            y=54+i*62
            c.create_rectangle(12,y,318,y+55,fill='#101f30',outline='#203e54')
            if i>=len(data):
                c.create_text(24,y+26,text='—  Veri bekleniyor',anchor='w',fill='#617b91',font=('Segoe UI',10)); continue
            rem,p,x,yy,duration,name=data[i]; sec=max(0,math.ceil(rem)); urgent=0<rem<=10; flash=int(now*2)%2==0
            col='#ff596b' if urgent else '#ffbd62' if 0<rem<=60 else '#65d9aa' if rem>0 else '#91a7b8'
            if urgent and flash: c.create_rectangle(12,y,318,y+55,fill='#3b1727',outline=col)
            c.create_rectangle(12,y,15,y+55,fill=col,outline='')
            c.create_text(24,y+12,text=f'#{p:02}  '+name.replace('Karus ','').replace(' Knight',''),anchor='w',fill='#d2e6f3',font=('Segoe UI',9,'bold'))
            c.create_text(24,y+33,text=f'X {x}   Y {yy}',anchor='w',fill='#8daec4',font=('Consolas',10))
            c.create_text(305,y+29,text=f'{sec//60:02}:{sec%60:02}' if rem>0 else '00:00',anchor='e',fill=col,font=('Consolas',22,'bold'))
            c.create_rectangle(24,y+47,305,y+50,fill='#26384a',outline='')
            c.create_rectangle(24,y+47,24+281*min(1,max(0,rem/duration)),y+50,fill=col,outline='')
            if rem>0: c.create_text(305,y+9,text='TAHMİN',anchor='e',fill=col,font=('Segoe UI',7))
            if rem<=0: c.create_text(305,y+9,text='TAHMİN DOLDU',anchor='e',fill=col,font=('Segoe UI',7))
        c.create_text(16,377,text='F9  Gizle   •   F10  '+('Sessiz' if self.muted else 'Ses açık'),anchor='w',fill='#7898ae',font=('Segoe UI',9))
    def animate(self):
        if self.dial.winfo_ismapped():
            c=self.dial; c.delete('motion'); t=time.monotonic()-self.animation_start
            active=bool(self.worker and self.worker.is_alive() and not self.stop.is_set())
            fx=self.effects.get(); phase=t*(95 if active else 28) if fx else 0
            pulse=(1+math.sin(t*3))/2 if fx else .5
            w,h=max(1,c.winfo_width()),max(1,c.winfo_height())
            x,y=320,200
            scale=min(w/640,h/400)
            c.coords(self.dial_button,w/2,h/2)
            def oval(r,**kw): c.create_oval(x-r,y-r,x+r,y+r,tags='motion',**kw)
            def line(a,b,d,e,**kw): c.create_line(a,b,d,e,tags='motion',**kw)
            for i in range(0,640,32): line(i,0,i,400,fill='#102333')
            for i in range(0,400,32): line(0,i,640,i,fill='#102333')
            for i in range(32):
                px=(i*97+t*(8+i%5) if fx else i*97)%640; py=(i*53-t*5 if fx else i*53)%400
                c.create_oval(px,py,px+2,py+2,fill='#31768b',outline='',tags='motion')
            for r in range(146,0,-4):
                g=(1-r/146)**2; oval(r,fill=f'#{int(8+10*g):02x}{int(21+55*g):02x}{int(34+75*g):02x}',outline='')
            for r in (177,166,151,130,108,85): oval(r,outline='#254b61')
            for i in range(72):
                a=i*math.tau/72; rr=174 if i%6==0 else 169
                line(x+160*math.cos(a),y+160*math.sin(a),x+rr*math.cos(a),y+rr*math.sin(a),fill='#54dfff' if (i*5+phase)%360<55 else '#31566b',width=2)
            for r,d,e,col in [(177,1,65,'#4ce6ff'),(151,-1,105,'#277bb6'),(130,1.6,35,'#b1f6ff'),(108,-.7,80,'#37b7db')]:
                c.create_arc(x-r,y-r,x+r,y+r,start=phase*d,extent=e,style='arc',outline=col,width=3,tags='motion')
            oval(85,outline='#a7f4ff' if self.hover else '#38b6d5',width=2+int(pulse*2))
            if active and fx:
                for j in range(3): oval(25+(t*48+j*50)%140,outline='#235e75')
                a=math.radians(-phase); line(x,y,x+150*math.cos(a),y+150*math.sin(a),fill='#49dfff',width=2)
            age=time.monotonic()-self.burst
            if fx and age<1.4:
                for j in range(3):
                    r=30+age*200-j*24
                    if r>0: oval(r,outline='#a9f5ff' if age<.4 else '#367f99',width=max(1,int(5-age*3)))
                for j in range(36):
                    a=j*math.tau/36; r=55+age*(100+j%5*22); px=x+r*math.cos(a); py=y+r*math.sin(a)
                    line(px,py,px-12*math.cos(a),py-12*math.sin(a),fill='#7beaff',width=2)
            # Animated reactor core: vector power symbol and orbiting energy nodes.
            corecol='#65ffd0' if active else '#55ddff'
            for r in range(70,15,-5):
                g=(1-r/75)*(.7+.3*pulse); oval(r,fill=f'#{int(9+12*g):02x}{int(28+65*g):02x}{int(43+85*g):02x}',outline='')
            for j in range(3):
                r=62+j*5; c.create_arc(x-r,y-r,x+r,y+r,start=phase*(1 if j%2==0 else -1)+j*120,extent=65,style='arc',outline=corecol,width=2,tags='motion')
            for j in range(6):
                a=math.radians(phase*1.8+j*60); px=x+55*math.cos(a); py=y+55*math.sin(a)
                c.create_oval(px-3,py-3,px+3,py+3,fill=corecol,outline='',tags='motion')
            c.create_arc(x-29,y-29,x+29,y+29,start=125,extent=290,style='arc',outline=corecol,width=6,tags='motion')
            line(x,y-36,x,y-5,fill=corecol,width=6,capstyle='round')
            c.create_text(x,125,text='N E U T R O N',fill='#c4f5ff',font=('Segoe UI',12,'bold'),tags='motion')
            c.create_text(x,270,text=self.fx_label if age<1.4 else ('RADAR AKTİF' if active else 'SİSTEM HAZIR'),fill='#65d9aa',font=('Segoe UI',10,'bold'),tags='motion')
            for px,anchor,txt in [(15,'w','01 / OPTİK TAKİP'),(625,'e','02 / CARNAC')]: c.create_text(px,18,text=txt,anchor=anchor,fill='#6196ad',font=('Consolas',10),tags='motion')
            c.scale('motion',0,0,scale,scale)
            c.move('motion',(w-640*scale)/2,(h-400*scale)/2)
            c.tag_lower('motion',self.dial_button)
        self.animation_job=self.root.after(40 if self.effects.get() else 250,self.animate)
    def update_center(self):
        import urllib.request, urllib.error, webbrowser, hashlib
        repo='https://github.com/yalcinh795-tech/Neutron-Overdrive'
        win=tk.Toplevel(self.root); win.title('NEUTRON UPDATE CENTER'); win.geometry('490x340'); win.configure(bg=BG)
        tk.Label(win,text='UPDATE CENTER',font=('Segoe UI',22,'bold'),fg=GOLD,bg=BG).pack(pady=18)
        tk.Label(win,text='Yüklü sürüm: v28.0.0',fg='white',bg=BG).pack()
        status=tk.StringVar(value='GitHub kontrol ediliyor...'); tk.Label(win,textvariable=status,fg=GREEN,bg=BG,wraplength=440).pack(pady=18)
        progress=ttk.Progressbar(win,length=380,maximum=100); progress.pack(pady=8)
        result=queue.Queue(); state={'busy':False}
        def check():
            try:
                req=urllib.request.Request('https://api.github.com/repos/yalcinh795-tech/Neutron-Overdrive/releases/latest',headers={'User-Agent':'Neutron-Overdrive','Accept':'application/vnd.github+json'})
                with urllib.request.urlopen(req,timeout=15) as r: data=json.load(r)
                tag=data['tag_name']; m=re.fullmatch(r'v?(\d+)\.(\d+)\.(\d+)',tag)
                if not m: raise ValueError('Geçersiz sürüm etiketi')
                asset=next((a for a in data.get('assets',[]) if a['name']=='Neutron-Overdrive.exe'),None)
                result.put(('check',(tag,tuple(map(int,m.groups()))>(28,0,0),asset)))
            except urllib.error.HTTPError as e: result.put(('error','Henüz yayımlanmış sürüm yok.' if e.code==404 else f'GitHub hatası: {e.code}'))
            except Exception as e: result.put(('error',str(e)))
        def download(asset,tag):
            import tempfile
            folder=None
            try:
                digest=asset.get('digest') or ''
                if not re.fullmatch(r'sha256:[0-9a-fA-F]{64}',digest): raise ValueError('SHA256 doğrulaması mevcut değil.')
                url=asset['browser_download_url']
                if url!=repo+'/releases/download/'+tag+'/Neutron-Overdrive.exe': raise ValueError('Beklenmeyen indirme adresi')
                size=int(asset['size'])
                if not 0<size<=350*1024*1024: raise ValueError('Geçersiz dosya boyutu')
                folder=Path(tempfile.mkdtemp(prefix='neutron-update-',dir=BASE)); target=folder/'new.exe'; h=hashlib.sha256(); count=0
                with urllib.request.urlopen(url,timeout=30) as r, target.open('wb') as f:
                    while True:
                        chunk=r.read(262144)
                        if not chunk: break
                        count+=len(chunk)
                        if count>size: raise ValueError('Dosya boyutu uyuşmuyor')
                        h.update(chunk); f.write(chunk); result.put(('progress',count*100/size))
                if count!=size or h.hexdigest().lower()!=digest[7:].lower(): raise ValueError('Dosya doğrulanamadı')
                with target.open('rb') as f:
                    if f.read(2)!=b'MZ': raise ValueError('Windows EXE değil')
                result.put(('ready',(folder,h.hexdigest())))
            except Exception as e:
                if folder:
                    import shutil; shutil.rmtree(folder,ignore_errors=True)
                result.put(('error',str(e)))
        def start(asset,tag):
            if not getattr(sys,'frozen',False) or os.name!='nt': status.set('Güncelleme yalnızca Windows EXE sürümünde çalışır.'); return
            if not messagebox.askyesno('Güncelleme',tag+' indirilsin ve uygulama yeniden başlatılsın mı?',parent=win): return
            state['busy']=True; install.config(state='disabled'); status.set('İndiriliyor...'); threading.Thread(target=download,args=(asset,tag),daemon=True).start()
        def apply(folder,digest):
            try:
                helper=folder/'apply.ps1'; helper.write_text(UPDATE_SCRIPT,encoding='utf-8-sig')
                self.stop.set(); self.db.commit()
                env=os.environ.copy(); env.update(NEUTRON_UPDATE_DIR=str(folder),NEUTRON_UPDATE_EXE=str(Path(sys.executable).resolve()),NEUTRON_UPDATE_PID=str(os.getpid()),NEUTRON_UPDATE_HASH=digest)
                env['PYINSTALLER_RESET_ENVIRONMENT']='1'
                for key in list(env):
                    if key.startswith('_PYI_') or key=='_MEIPASS2': env.pop(key,None)
                subprocess.Popen(['powershell.exe','-NoProfile','-NonInteractive','-ExecutionPolicy','Bypass','-File',str(helper)],env=env,creationflags=subprocess.CREATE_NO_WINDOW)
                self.close()
            except Exception as e: status.set(str(e)); state['busy']=False
        def poll():
            if not win.winfo_exists(): return
            try:
                while True:
                    kind,value=result.get_nowait()
                    if kind=='check':
                        tag,new,asset=value; status.set(('Yeni sürüm: '+tag) if new else 'Güncel sürüm kullanılıyor. GitHub: '+tag)
                        if new and asset: install.config(state='normal',command=lambda a=asset,t=tag:start(a,t))
                        elif new: status.set('Yeni sürüm var ancak EXE dosyası yok.')
                    elif kind=='progress': progress['value']=value; status.set(f'İndiriliyor: %{value:.0f}')
                    elif kind=='ready': status.set('Doğrulandı. Yeniden başlatılıyor...'); apply(*value); return
                    elif kind=='error': status.set(value); state['busy']=False
            except queue.Empty: pass
            win.after(150,poll)
        install=tk.Button(win,text='Güncellemeyi yükle',state='disabled',bg='#17617b',fg='white'); install.pack(pady=8)
        tk.Button(win,text='GitHub sürümleri',command=lambda:webbrowser.open(repo+'/releases')).pack(pady=8)
        win.protocol('WM_DELETE_WINDOW',lambda: None if state['busy'] else win.destroy())
        threading.Thread(target=check,daemon=True).start(); win.after(150,poll)

    def maximize(self):
        try: self.root.state('normal' if self.root.state()=='zoomed' else 'zoomed')
        except tk.TclError: pass
    def toggle_hud(self):
        self.hud_visible=not self.hud_visible
        (self.hud.deiconify if self.hud_visible else self.hud.withdraw)()
    def mute(self):
        self.muted=not self.muted
        self.hud_status.config(text='F10 • Ses kapalı' if self.muted else 'F10 • Ses açık')
    def selected(self):
        sel=self.tree.selection()
        if not sel: messagebox.showinfo('Bölge','Tablodan bir bölge seç.'); return None
        return int(sel[0])
    def add_point(self):
        name='Giant Golem' if self.zone.get()=='GG SLOT' else simpledialog.askstring('Yaratık','Karus Dispatched Knight veya Karus Grudge Knight',initialvalue='Karus Dispatched Knight')
        if name not in (['Giant Golem'] if self.zone.get()=='GG SLOT' else NAMES[1:3]): return
        xy=simpledialog.askstring('Konum','X,Y koordinatı',initialvalue=','.join(map(str,self.last.get('xy',('','')))))
        if not xy: return
        try:
            x,y=map(int,xy.split(',')); assert 0<=x<=9999 and 0<=y<=9999
        except Exception: messagebox.showerror('Konum','X,Y biçiminde iki sayı gir.'); return
        if self.db.execute('SELECT 1 FROM points WHERE zone=? AND name=? AND x=? AND y=?',(self.zone.get(),name,x,y)).fetchone():
            messagebox.showinfo('Bölge','Bu nokta zaten kayıtlı.'); return
        self.db.execute('INSERT INTO points(zone,name,x,y) VALUES(?,?,?,?)',(self.zone.get(),name,x,y)); self.db.commit()
    def confirm_candidate(self):
        p=self.selected()
        if p is None: return
        row=self.db.execute("SELECT ts FROM events WHERE point=? AND kind='death_candidate' ORDER BY ts DESC LIMIT 1",(p,)).fetchone()
        if not row or not 0<=time.time()-row[0]<=120:
            messagebox.showinfo('Ölüm adayı','Son iki dakikada uygun aday yok.'); return
        ts=row[0]
        if self.db.execute("SELECT 1 FROM events WHERE point=? AND ts=? AND kind IN ('manual_death','measured_death','cancelled_death')",(p,ts)).fetchone(): return
        if not messagebox.askyesno('Ölüm adayı','Bu noktada algılanan ölümü gerçekten gördün mü?'): return
        self.db.execute("UPDATE events SET kind='cancelled_death' WHERE point=? AND kind='manual_death'",(p,))
        self.db.execute('INSERT OR REPLACE INTO timers VALUES(?,?,?)',(p,ts,self.duration(p) or 0))
        self.db.execute('INSERT INTO events VALUES(?,?,?,?,?,?)',(ts,self.session,self.zone.get(),p,'manual_death','confirmed OCR candidate')); self.db.commit()
    def cancel_timer(self):
        p=self.selected()
        if p is None: return
        if not messagebox.askyesno('Sayaç','Bu sayacı ve açık ölçümü iptal et?'): return
        self.db.execute('DELETE FROM timers WHERE point=?',(p,))
        self.db.execute("UPDATE events SET kind='cancelled_death' WHERE point=? AND kind='manual_death'",(p,)); self.db.commit()
    def set_duration(self):
        p=self.selected()
        if p is None: return
        sec=simpledialog.askinteger('Süre','Tahmini respawn süresi (saniye)',minvalue=1,maxvalue=86400)
        if sec is not None: self.db.execute('INSERT OR REPLACE INTO durations VALUES(?,?)',(p,sec)); self.db.commit()
    def learned(self,p):
        # Pool confirmed observations by creature and zone, not by location.
        vals=[r[0] for r in self.db.execute('SELECT s.seconds FROM samples s JOIN points q ON q.id=s.point JOIN points p ON p.zone=q.zone AND p.name=q.name WHERE p.id=? AND s.seconds BETWEEN 1 AND 86400',(p,))]
        sec,good,total,_=estimate(vals)
        return sec,good,total
    def backup_db(self,silent=False):
        try:
            self.db.commit()
            folder=BASE/'backups'; folder.mkdir(exist_ok=True)
            target=folder/('neutron-'+time.strftime('%Y%m%d-%H%M%S')+'.sqlite3')
            with sqlite3.connect(target) as dest: self.db.backup(dest)
            if silent:
                for old in sorted(folder.glob('neutron-*.sqlite3'),reverse=True)[10:]: old.unlink()
            if not silent: messagebox.showinfo('Yedek',str(target))
        except Exception as e:
            if not silent: messagebox.showerror('Yedek',str(e))
    def analytics(self):
        win=tk.Toplevel(self.root); win.title('NEUTRON / Intelligence Lab'); win.geometry('780x510'); win.configure(bg=BG)
        tk.Label(win,text='INTELLIGENCE LAB',font=('Segoe UI',23,'bold'),fg=GOLD,bg=BG).pack(pady=15)
        zone=self.zone.get()
        scans,coords=self.db.execute('SELECT count(*),count(x) FROM scans WHERE zone=?',(zone,)).fetchone()
        events=dict(self.db.execute('SELECT kind,count(*) FROM events WHERE zone=? GROUP BY kind',(zone,)))
        tk.Label(win,text=f'{zone}   |   {scans} tarama   |   {coords} koordinat   |   {events.get("death_candidate",0)} ölüm adayı',fg=GREEN,bg=BG).pack(pady=8)
        tree=ttk.Treeview(win,columns=('mob','n','pred','spread','source'),show='headings')
        for k,t,w in [('mob','Yaratık',200),('n','Uyumlu / toplam',120),('pred','Tahmin',100),('spread','Sapma',90),('source','Durum',130)]:
            tree.heading(k,text=t); tree.column(k,width=w,anchor='center')
        tree.pack(fill='both',expand=True,padx=12,pady=12)
        for name, in self.db.execute('SELECT DISTINCT name FROM points WHERE zone=?',(zone,)):
            vals=[v for v, in self.db.execute('SELECT s.seconds FROM samples s JOIN points p ON p.id=s.point WHERE p.zone=? AND p.name=?',(zone,name))]
            sec,g,n,spread=estimate(vals)
            tree.insert('','end',values=(name,f'{g}/{n}',f'{sec:.1f} sn' if sec else '—',f'±{spread:.1f} sn' if spread is not None else '—','Öğrenildi' if sec else 'Veri bekliyor'))
        tk.Label(win,text='Sapma, uyumlu geçmiş ölçümlerin en büyük farkıdır; garanti veya olasılık değildir.\nÖlüm adayları doğrulanmış ölüm değildir. Ölçüm için Kesildi → Yeniden görüldü.',fg='#aeb4bf',bg=BG,wraplength=720).pack(pady=10)
    def duration(self,p):
        row=self.db.execute('SELECT seconds FROM durations WHERE point=?',(p,)).fetchone()
        if row: return row[0]
        learned,_,_=self.learned(p)
        if learned is not None: return learned
        row=self.db.execute('SELECT zone FROM points WHERE id=?',(p,)).fetchone()
        return 300 if row and row[0]=='GG SLOT' else None
    def learning_center(self):
        win=tk.Toplevel(self.root); win.title('NEUTRON / Öğrenme merkezi'); win.geometry('720x420'); win.configure(bg=BG)
        tk.Label(win,text='ÖĞRENME MERKEZİ',font=('Segoe UI',20,'bold'),fg=GOLD,bg=BG).pack(pady=12)
        tk.Label(win,text='Aynı bölge ve yaratık türündeki doğrulanmış ölçümler birleştirilir.',fg='white',bg=BG,wraplength=650).pack()
        tree=ttk.Treeview(win,columns=('zone','mob','n','time'),show='headings')
        for k,t,w in [('zone','Bölge',100),('mob','Yaratık',220),('n','Uyumlu / toplam',130),('time','Öğrenilen süre',140)]:
            tree.heading(k,text=t); tree.column(k,width=w,anchor='center')
        tree.pack(fill='both',expand=True,padx=12,pady=12)
        for p,z,n in self.db.execute('SELECT min(id),zone,name FROM points GROUP BY zone,name'):
            sec,good,total=self.learned(p)
            tree.insert('','end',values=(z,n,f'{good}/{total}',f'{sec:.1f} sn' if sec is not None else 'Yetersiz veri'))
        tk.Label(win,text='En az 3 uyumlu ölçüm ve %75 tutarlılık gerekir. Ölçüm: Kesildi → Yeniden görüldü.\nGG 300 sn yalnızca denemedir; Bowl süreleri henüz doğrulanmadı.',fg='#aeb4bf',bg=BG,wraplength=650).pack(pady=8)
    def manual_death(self):
        p=self.selected()
        if p is None: return
        now=time.time(); sec=self.duration(p)
        self.db.execute("UPDATE events SET kind='cancelled_death' WHERE point=? AND kind='manual_death'",(p,)); self.db.execute('INSERT OR REPLACE INTO timers VALUES(?,?,?)',(p,now,sec or 0)); self.db.execute('INSERT INTO events VALUES(?,?,?,?,?,?)',(now,self.session,self.zone.get(),p,'manual_death','user confirmed')); self.db.commit()
    def manual_spawn(self):
        p=self.selected()
        if p is None: return
        t=self.db.execute('SELECT ts FROM events WHERE point=? AND kind=? ORDER BY ts DESC LIMIT 1',(p,'manual_death')).fetchone()
        if not t: messagebox.showinfo('Ölçüm','Önce Kesildi düğmesine bas.'); return
        now=time.time(); dt=now-t[0]
        if not 1<=dt<=86400: return
        if not messagebox.askyesno('Ölçüm',f'{dt:.1f} sn: aynı yaratığın yeni doğumunu doğruluyor musun?'): return
        self.db.execute('INSERT INTO samples VALUES(?,?,?)',(p,now,dt)); self.db.execute('DELETE FROM timers WHERE point=?',(p,)); self.db.execute('INSERT INTO events VALUES(?,?,?,?,?,?)',(now,self.session,self.zone.get(),p,'manual_spawn','user confirmed')); self.db.execute('UPDATE events SET kind=? WHERE point=? AND kind=?',('measured_death',p,'manual_death')); self.db.commit()
    def drag_start(self,e): self.drag=(e.x_root-self.hud.winfo_x(),e.y_root-self.hud.winfo_y())
    def drag_move(self,e): self.hud.geometry(f'+{max(0,e.x_root-self.drag[0])}+{max(0,e.y_root-self.drag[1])}')
    def enqueue_voice(self,msg,deadline):
        try: self.voice.put_nowait((msg,deadline))
        except queue.Full: pass
    def speak(self):
        import subprocess
        # One persistent speech process, no repeated PowerShell startup per number.
        ps="Add-Type -AssemblyName System.Speech; $s=New-Object System.Speech.Synthesis.SpeechSynthesizer; $v=$s.GetInstalledVoices() | Where-Object {$_.VoiceInfo.Culture.Name -eq 'tr-TR'} | Select-Object -First 1; if(-not $v){exit 2}; $s.SelectVoice($v.VoiceInfo.Name); [Console]::InputEncoding=[System.Text.Encoding]::UTF8; $s.Rate=3; while($null -ne ($l=[Console]::ReadLine())){$s.Speak($l)}"
        proc=None
        while True:
            msg,deadline=self.voice.get()
            if self.muted or time.time()>deadline: continue
            try:
                if proc is None or proc.poll() is not None:
                    env=os.environ.copy()
                    env['PYINSTALLER_RESET_ENVIRONMENT']='1'
                    for key in list(env):
                        if key.startswith('_PYI_') or key=='_MEIPASS2': env.pop(key,None)
                    proc=subprocess.Popen(['powershell.exe','-NoProfile','-NonInteractive','-Command',ps],stdin=subprocess.PIPE,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL,env=env,creationflags=getattr(subprocess,'CREATE_NO_WINDOW',0))
                    self.voice_proc=proc
                proc.stdin.write((msg+'\n').encode('utf-8')); proc.stdin.flush()
            except Exception:
                if winsound: winsound.MessageBeep()
    def toggle(self):
        self.burst=time.monotonic(); self.fx_label="RADAR KOMUTU"
        if self.worker and self.worker.is_alive(): self.stop.set(); return
        self.stop.clear(); self.session=str(time.time_ns()); self.active=self.zone.get().strip() or 'BOWL'; self.zone.set(self.active); self.entry.config(state='disabled'); self.last={}; self.btn.config(text='TARAMAYI DURDUR'); self.status.set('5 saniye sonra tarama'); self.worker=threading.Thread(target=self.scan,daemon=True); self.worker.start()
    def scan(self):
        from concurrent.futures import ThreadPoolExecutor
        try:
            if self.stop.wait(5): return
            with ThreadPoolExecutor(max_workers=1) as pool:
                future=None; frames=[]; captured=0
                while not self.stop.is_set():
                    im=ImageGrab.grab(); ts=time.time()
                    if list(im.size)!=CFG['resolution']:
                        if abs(im.width/im.height-1366/768)>.025: raise ValueError('16:9 ekran gerekli; OCR kalibrasyonu kontrol edilmeli')
                        im=im.resize(tuple(CFG['resolution']),Image.Resampling.LANCZOS)
                    frames.append((ts,bar_value(im,CFG)))
                    if future is not None and future.done():
                        self.q.put(('bars',frames)); self.q.put(('scan', (captured,*future.result()))); frames=[]; future=None
                    if future is None:
                        captured=ts; future=pool.submit(analyze,im,CFG)
                    self.stop.wait(.10)
        except Exception as e: self.q.put(('error',str(e)))
        finally: self.q.put(('stop',None))
    def fast_bars(self,frames):
        # Fast observations are evidence only; OCR identifies the target.
        self.last['fast']=(self.last.get('fast',[])+frames)[-150:]
        self.last['fast_count']=self.last.get('fast_count',0)+len(frames)
    def event(self,ts,p,k,d=''):
        if hasattr(self,'burst') and k in ('death_candidate','combat_observation'):
            self.burst=time.monotonic(); self.fx_label='ÖLÜM ADAYI' if k=='death_candidate' else 'HEDEF ALGILANDI'
        self.db.execute('INSERT INTO events VALUES(?,?,?,?,?,?)',(ts,self.session,self.active,p,k,d))
    def process(self,data):
        ts,raw,name,bar,cr,coord,chat=data
        xy=self.coordinate(cr,ts)
        self.db.execute('INSERT INTO scans VALUES(?,?,?,?,?,?,?,?,?,?)',(ts,self.session,self.active,name,*(xy or (None,None)),bar,raw,cr,chat))
        self.status.set(f'{name} | Kırmızı oran {bar*100:.0f}% | Oyuncu {xy or "?"}')
        bowl=self.active.upper()=='BOWL'
        if (bowl and name not in ('Karus Dispatched Knight','Karus Grudge Knight')) or (not bowl and name!='Giant Golem'): name='?'
        lines=[norm(l) for l in chat.splitlines() if norm(l)]
        old=self.last.get('lines')
        new=[] if old is None else [l for l in lines if l not in old]
        if lines: self.last['lines']=lines
        loot=any('pickedup' in l for l in new)
        stop=any('stopattack' in l for l in new)
        damage=any('received' in l and 'damage' in l for l in new)
        if loot or stop or damage: self.event(ts,None,'chat_evidence',f'loot={loot}; stop={stop}; damage={damage}')
        prev=self.last.get('target'); active=name in NAMES and bar>.015
        if prev:
            fast=[v for t,v in self.last.get('fast',[]) if prev['ts']<=t<=ts]
            low=min([prev['bar']]+[v for v in fast if v>.005])
            vanished=bar<.005 or any(v<.005 for v in fast)
            switched=active and (name!=prev['name'] or bar-prev['bar']>.22)
            ended=vanished or switched or not active
            if ts-prev['ts']>5: self.last.pop('target',None); prev=None
            elif ended:
                decline=prev['peak']-low>.08 and low<.35
                score=int(decline)*2+int(vanished)+int(loot)+int(stop)
                pos=prev.get('xy')
                if score>=4 and decline and vanished and (loot or stop) and not switched and pos and ts-prev.get('xyts',0)<=4:
                    candidates=self.near(prev['name'],pos)
                    if len(candidates)<=1:
                        p=candidates[0] if candidates else self.db.execute('INSERT INTO points(zone,name,x,y) VALUES(?,?,?,?)',(self.active,prev['name'],*pos)).lastrowid
                        self.event(ts,p,'death_candidate',f'score={score}; low={low:.3f}; loot={loot}; stop={stop}; approximate')
                        if bowl and candidates and not self.db.execute('SELECT 1 FROM timers WHERE point=? AND death+duration>?',(p,ts)).fetchone() and not self.db.execute('SELECT 1 FROM events WHERE point=? AND kind=?',(p,'manual_death')).fetchone():
                            sec=self.duration(p)
                            if sec:
                                self.db.execute('INSERT OR REPLACE INTO timers VALUES(?,?,?)',(p,ts,sec))
                                self.event(ts,p,'estimated_timer_started','OCR candidate; not confirmed')
                        if not bowl and not self.db.execute('SELECT 1 FROM timers WHERE point=? AND death+duration>?',(p,ts)).fetchone() and not self.db.execute('SELECT 1 FROM events WHERE point=? AND kind=?',(p,'manual_death')).fetchone():
                            self.db.execute('INSERT OR REPLACE INTO timers VALUES(?,?,?)',(p,ts,300))
                            self.event(ts,p,'test_timer_started','300 s; unverified death')
                    else: self.event(ts,None,'ambiguous_death','Multiple nearby points')
                else: self.event(ts,None,'uncertain_end',f'score={score}; position={pos}')
                self.last.pop('target',None); prev=None
        if active:
            if prev is None:
                prev=dict(name=name,peak=bar); self.last['target']=prev
                self.event(ts,None,'combat_observation',name)
            prev.update(ts=ts,bar=bar,peak=max(prev['peak'],bar))
            if xy: prev.update(xy=xy,xyts=ts)
            elif self.last.get('xy') and ts-self.last.get('xyts',0)<=3: prev.update(xy=self.last['xy'],xyts=self.last['xyts'])
        self.db.commit()
    def coordinate(self,raw,ts):
        # Only parse the pair immediately following the zone label.
        m=re.search(r'(?:Morad|Karus|Ronark Land|Colony Zone)\s+([0-9BSOIlbsoil]{1,4})\s*[,.:]\s*([0-9BSOIlbsoil]{1,4})(?![0-9A-Za-z])',raw,re.I)
        if not m: return None
        tr=str.maketrans('BbSsOoIil','885500111')
        xy=tuple(int(v.translate(tr)) for v in m.groups())
        if self.last.get('xy') and ts-self.last['xyts']<30:
            if max(abs(a-b) for a,b in zip(xy,self.last['xy']))>max(12, min(60, 8*(ts-self.last['xyts']))):
                return None
        elif not self.last.get('xy') or ts-self.last['xyts']>=30:
            candidate=self.last.get('coord_seed')
            self.last['coord_seed']=xy
            if not candidate or max(abs(a-b) for a,b in zip(xy,candidate))>8: return None
        self.last.update(xy=xy,xyts=ts)
        return xy
    def near(self,name,xy):
        return [i for i,x,y in self.db.execute('SELECT id,x,y FROM points WHERE zone=? AND name=?',(self.active,name)) if max(abs(x-xy[0]),abs(y-xy[1]))<=5]
    def refresh(self):
        zone=self.zone.get(); now=time.time(); rows=[]
        for p,n,x,y in self.db.execute('SELECT id,name,x,y FROM points WHERE zone=?',(zone,)):
            samples=[r[0] for r in self.db.execute('SELECT seconds FROM samples WHERE point=?',(p,))]; med=statistics.median(samples) if samples else None
            good=[v for v in samples if med and abs(v-med)<=max(3,med*.05)]; avg=statistics.median(good) if len(good)>=3 else None
            timer=self.db.execute('SELECT death,duration FROM timers WHERE point=?',(p,)).fetchone() 
            death,avg=timer if timer else (None,self.duration(p))
            rem=death+avg-now if death and avg else None
            state='Veri topluyor' if not avg else 'Bekleniyor' if rem is None else 'Tahmini süre doldu' if rem<=0 else f'{int(rem)//60:02}:{int(rem)%60:02}'
            if rem is not None and -2<rem<=60:
                import math
                sec=max(0,math.ceil(rem))
                if sec in (60,30,*range(0,11)):
                    key=(p,death,sec)
                    if key not in self.alerted:
                        self.alerted.add(key)
                        if len(self.alerted)>2000: self.alerted={k for k in self.alerted if now-k[1]<86400}
                        msg=(f'{p}. bölge, {sec} saniye' if sec in (60,30,10) else 'Tahmini çıkış zamanı' if sec==0 else ['sıfır','bir','iki','üç','dört','beş','altı','yedi','sekiz','dokuz','on'][sec])
                        self.enqueue_voice(msg,now+0.8 if sec<=10 else now+3)
            rows.append((p,n,x,y,len(good),avg,state))
        hud_data=[]
        for p,n,x,y,k,a,st in rows:
            t=self.db.execute('SELECT death,duration FROM timers WHERE point=?',(p,)).fetchone() 
            if t and t[1]>0: hud_data.append((t[0]+t[1]-now,p,x,y,t[1],n))
        hud_data.sort(key=lambda v:(v[0]<-5, max(0,v[0])))
        self.draw_hud(hud_data[:5],now)
        selected=self.tree.selection()
        existing=set(self.tree.get_children()); wanted={str(r[0]) for r in rows}
        for iid in existing-wanted: self.tree.delete(iid)
        for p,n,x,y,k,a,st in rows:
            vals=(n,f'{x}, {y}',k,(f'{a:.1f} sn' if a else '—'),st)
            if str(p) in existing: self.tree.item(str(p),values=vals)
            else: self.tree.insert('', 'end',iid=str(p),values=vals)
        self.draw_map(rows,hud_data)
        count=self.db.execute('SELECT count(*) FROM scans WHERE zone=?',(zone,)).fetchone()[0]; self.info.set(f'{len(rows)} nokta • {count} OCR • {self.last.get("fast_count",0)} hızlı kare • GG: deneme • Bowl: tahmin / ölçüm')
    def map_select(self,e):
        if not self.map_hits: return
        x,y,p=min(self.map_hits,key=lambda v:(v[0]-e.x)**2+(v[1]-e.y)**2)
        if (x-e.x)**2+(y-e.y)**2<=625 and self.tree.exists(str(p)):
            self.tree.selection_set(str(p)); self.tree.see(str(p)); self.tree.focus(str(p))
    def draw_map(self,rows,timers):
        if not self.map.winfo_ismapped(): return
        c=self.map; w=max(c.winfo_width(),320); h=max(c.winfo_height(),180); c.delete('all'); self.map_hits=[]
        for x in range(0,w,25): c.create_line(x,0,x,h,fill='#183044')
        for y in range(0,h,25): c.create_line(0,y,w,y,fill='#183044')
        c.create_text(12,12,anchor='nw',text='TAKTİK HARİTA  /  GÖZLEM KOORDİNATLARI',fill=GOLD,font=('Segoe UI',9,'bold'))
        if not rows:
            c.create_text(w/2,h/2,text='Henüz gözlem noktası yok',fill=GREEN); return
        xs=[r[2] for r in rows]; ys=[r[3] for r in rows]; scale=min((w-100)/max(10,max(xs)-min(xs)),(h-90)/max(10,max(ys)-min(ys)))
        times={v[1]:v[0] for v in timers}; selected=self.tree.selection()
        active=[v for v in timers if v[0]>0]; nextid=min(active)[1] if active else None
        for p,n,x,y,k,a,st in rows:
            px=w/2+(x-(min(xs)+max(xs))/2)*scale; py=h/2+(y-(min(ys)+max(ys))/2)*scale
            rem=times.get(p); col='#71899c' if rem is None or rem<=0 else '#ff596b' if rem<=10 else '#ffbd62' if rem<=60 else GREEN
            self.map_hits.append((px,py,p)); c.create_oval(px-7,py-7,px+7,py+7,fill=col,outline='white' if str(p) in selected else col,width=2)
            if p==nextid: c.create_oval(px-12,py-12,px+12,py+12,outline=GOLD,width=2)
            c.create_text(px,py+17,text=f'#{p} {st if rem is not None and rem>0 else "—"}',fill=col,font=('Segoe UI',8))
        c.create_text(12,h-12,anchor='sw',text='Noktaya tıkla • Halka: sıradaki tahmin • Gerçek oyun haritası değildir',fill='#9ab0c1',font=('Segoe UI',8))
    def check_startup(self):
        def worker():
            import urllib.request
            try:
                req=urllib.request.Request('https://api.github.com/repos/yalcinh795-tech/Neutron-Overdrive/releases/latest',headers={'User-Agent':'Neutron-Overdrive'})
                with urllib.request.urlopen(req,timeout=8) as response: data=json.load(response)
                m=re.fullmatch(r'v?(\d+)\.(\d+)\.(\d+)',data['tag_name'])
                if m and tuple(map(int,m.groups()))>(28,0,0): self.q.put(('update_notice','Yeni sürüm: '+data['tag_name']))
            except Exception: pass
        threading.Thread(target=worker,daemon=True).start()
    def poll(self):
        try:
            down=bool(ctypes.windll.user32.GetAsyncKeyState(0x77)&0x8000)
            if down and not self.down: self.toggle()
            self.down=down
            f9=bool(ctypes.windll.user32.GetAsyncKeyState(0x78)&0x8000)
            if f9 and not self.f9:
                self.hud_visible=not self.hud_visible
                if self.hud_visible: self.hud.deiconify()
                else: self.hud.withdraw()
            self.f9=f9
            f10=bool(ctypes.windll.user32.GetAsyncKeyState(0x79)&0x8000)
            if f10 and not self.f10: self.mute()
            self.f10=f10
        except Exception: pass
        for _ in range(30):
            if self.q.empty(): break
            k,v=self.q.get_nowait()
            if k=='scan': self.process(v)
            elif k=='bars': self.fast_bars(v)
            elif k=='error': self.status.set('HATA: '+v)
            elif k=='update_notice': self.update_notice.set(v)
            else: self.btn.config(text='TARAMAYI BAŞLAT'); self.entry.config(state='readonly'); self.last={}; self.status.set('Tarama durdu' if not self.status.get().startswith('HATA:') else self.status.get())
        if time.monotonic()-self.refresh_at>=.4:
            self.refresh_at=time.monotonic(); self.refresh()
        self.root.after(100,self.poll)
    def export(self):
        for table in ('scans','events','points','samples','timers','durations'):
            cur=self.db.execute('SELECT * FROM '+table)
            with open(BASE/f'neutron_v14_{table}.csv','w',encoding='utf-8-sig',newline='') as f:
                writer=csv.writer(f); writer.writerow([d[0] for d in cur.description]); writer.writerows(cur)
        messagebox.showinfo('CSV','Altı CSV dosyası program klasörüne kaydedildi.')
    def close(self): self.root.after_cancel(self.animation_job); self.stop.set(); self.db.commit(); self.db.close(); self.root.destroy(); self.voice_proc and self.voice_proc.terminate()
def replay(path):
    class Status:
        def set(self,v): pass
    r=Radar.__new__(Radar); r.db=sqlite3.connect(':memory:'); r.last={}; r.status=Status()
    r.db.executescript('CREATE TABLE scans(ts REAL,session TEXT,zone TEXT,name TEXT,x INTEGER,y INTEGER,bar REAL,raw TEXT,coordraw TEXT,chat TEXT); CREATE TABLE events(ts REAL,session TEXT,zone TEXT,point INTEGER,kind TEXT,detail TEXT); CREATE TABLE points(id INTEGER PRIMARY KEY,zone TEXT,name TEXT,x INTEGER,y INTEGER); CREATE TABLE samples(point INTEGER,ts REAL,seconds REAL); CREATE TABLE timers(point INTEGER PRIMARY KEY,death REAL,duration REAL); CREATE TABLE durations(point INTEGER PRIMARY KEY,seconds REAL);')
    with open(path,encoding='utf-8-sig',newline='') as f:
        for row in csv.DictReader(f):
            key=(row['session'],row['zone'])
            if getattr(r,'key',None)!=key: r.last={}; r.key=key; r.session,r.active=key; r.active='GG SLOT'
            r.process((float(row['ts']),row['raw'],row['name'],float(row['bar']),row['coordraw'],None,row['chat']))
    print('Scans / coordinates:',r.db.execute('SELECT count(*),count(x) FROM scans').fetchone())
    print('Events:',r.db.execute('SELECT kind,count(*) FROM events GROUP BY kind').fetchall())
    print('Timers:',r.db.execute('SELECT * FROM timers').fetchall())
    print('Points:',r.db.execute('SELECT * FROM points').fetchall())
if __name__=='__main__':
    import sys
    if len(sys.argv)==3 and sys.argv[1]=='--replay': replay(sys.argv[2])
    else:
        # Set DPI awareness before creating any Windows window.
        try:
            ctypes.windll.shcore.SetProcessDpiAwareness(2)
        except Exception:
            try: ctypes.windll.user32.SetProcessDPIAware()
            except Exception: pass
        root=tk.Tk()
        try: root.iconbitmap(str(Path(__file__).resolve().with_name('Neutron.ico')))
        except Exception: pass
        Radar(root); root.mainloop()
